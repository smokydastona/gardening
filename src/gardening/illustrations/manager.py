"""Resumable, idempotent candidate generation and library status.

Candidates are written to ``plant_illustrations/pending_review/<KEY>/`` with sidecars the
existing human ``approve`` command accepts. This module never writes to the approved
directory and never sets an approval state.
"""

from __future__ import annotations

import csv
import json
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from PIL import Image

from gardening.illustrations.evidence import EvidenceCheck, evidence_snapshot, load_evidence, read_registry
from gardening.illustrations.providers import Adapter, GenerationRequest, ProviderError
from gardening.illustrations.prompts import PROMPT_VERSION, build_prompt
from gardening.illustrations.publication_gate import keyify, publication_problem, sha256_file
from gardening.illustrations.quality import dhash, inspect_image

PENDING = "plant_illustrations/pending_review"
EXPLORATORY = "plant_illustrations/exploratory"
REJECTED = "plant_illustrations/rejected"
APPROVED = "plant_illustrations/approved"
JOURNAL = "plant_illustrations/reports/generation_journal.jsonl"

STATUSES = (
    "EVIDENCE_INCOMPLETE",
    "READY_FOR_GENERATION",
    "BOTANICAL_REVIEW_REQUIRED",
    "APPROVED",
    "PUBLICATION_ELIGIBLE",
)


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def candidate_name(adapter: Adapter, prompt_version: str, index: int, size: str, quality: str) -> str:
    base = f"{adapter.provider}-{adapter.model}-p{prompt_version}-{size}-{quality}-{index:02d}"
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in base)


def journal(repo: Path, entry: dict) -> None:
    path = repo / JOURNAL
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps({"at_utc": _now(), **entry}, ensure_ascii=False) + "\n")


def plant_status(repo: Path, row: dict[str, str]) -> tuple[str, list[str]]:
    key = keyify(row["display_name"])
    approved = repo / APPROVED / f"{key}.png"
    if approved.is_file():
        problem = publication_problem(approved)
        return ("APPROVED" if problem else "PUBLICATION_ELIGIBLE", [problem] if problem else [])
    pending = repo / PENDING / key
    if pending.is_dir() and any(pending.glob("*.png")):
        return "BOTANICAL_REVIEW_REQUIRED", []
    check = load_evidence(repo, row)
    if not check.eligible:
        return "EVIDENCE_INCOMPLETE", check.problems
    return "READY_FOR_GENERATION", []


def library_status(repo: Path) -> list[dict[str, str]]:
    rows = []
    for row in read_registry(repo):
        status, notes = plant_status(repo, row)
        rows.append(
            {
                "plant_id": row["plant_id"],
                "display_name": row["display_name"],
                "category": row["category"],
                "status": status,
                "blockers": "; ".join(notes[:3]),
            }
        )
    return rows


def write_library_status(repo: Path) -> Path:
    rows = library_status(repo)
    out = repo / "reports" / "ILLUSTRATION_LIBRARY_STATUS.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return out


def select_plants(
    rows: Iterable[dict[str, str]], plant_ids: list[str] | None = None, categories: list[str] | None = None
) -> list[dict[str, str]]:
    chosen = [
        r
        for r in rows
        if (not plant_ids or r["plant_id"] in plant_ids) and (not categories or r["category"] in categories)
    ]
    unknown = set(plant_ids or ()) - {r["plant_id"] for r in chosen}
    if unknown:
        raise ValueError(f"unknown plant IDs: {', '.join(sorted(unknown))}")
    return chosen


def generate_candidates(
    repo: Path,
    rows: list[dict[str, str]],
    adapter: Adapter,
    *,
    count: int = 1,
    size: str,
    quality: str = "high",
    style_reference: Path | None = None,
    force: bool = False,
    log: Callable[[str], None] = print,
) -> dict[str, int]:
    """Generate ``count`` candidates per eligible plant; existing candidates are skipped."""
    tally = {"generated": 0, "skipped_existing": 0, "blocked": 0, "failed": 0}
    try:
        for row in rows:
            key = keyify(row["display_name"])
            check = load_evidence(repo, row)
            if not check.eligible:
                tally["blocked"] += 1
                journal(repo, {"plant_id": row["plant_id"], "event": "blocked", "reasons": check.problems})
                log(f"BLOCKED {row['plant_id']}: {check.problems[0]}")
                continue
            if (repo / APPROVED / f"{key}.png").exists() and not force:
                tally["skipped_existing"] += 1
                log(f"SKIP {row['plant_id']}: approved artwork exists; it is never regenerated automatically")
                continue
            spec = build_prompt(
                check.evidence, row["category"], row.get("subcategory", ""), has_style_reference=bool(style_reference)
            )
            references = list(check.reference_paths) + ([style_reference] if style_reference else [])
            for index in range(1, count + 1):
                name = candidate_name(adapter, PROMPT_VERSION, index, size, quality)
                target = repo / PENDING / key / f"{name}.png"
                if target.exists() or target.with_suffix(".json").exists():
                    tally["skipped_existing"] += 1
                    continue
                try:
                    result = adapter.generate(
                        GenerationRequest(spec["prompt"], references, size=size, quality=quality)
                    )
                except ProviderError as error:
                    tally["failed"] += 1
                    journal(repo, {"plant_id": row["plant_id"], "candidate": name, "event": "failed", "error": str(error)})
                    log(f"FAILED {row['plant_id']} {name}: {error}")
                    continue
                _store_candidate(repo, row, check, spec, result, target, name, style_reference, size, quality)
                tally["generated"] += 1
                journal(repo, {"plant_id": row["plant_id"], "candidate": name, "event": "generated"})
                log(f"GENERATED {row['plant_id']} {name} (pending human review)")
    except KeyboardInterrupt:
        journal(repo, {"event": "cancelled", "tally": tally})
        log("Cancelled; rerun the same command to resume (finished candidates are skipped).")
        raise
    return tally


def _store_candidate(repo, row, check: EvidenceCheck, spec, result, target: Path, name, style_reference, size, quality):
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as temp:
        staged = Path(temp) / "candidate.png"
        staged.write_bytes(result.image)
        with Image.open(staged) as image:
            image.verify()
        others = {}
        for other in target.parent.glob("*.png"):
            try:
                with Image.open(other) as handle:
                    others[other.name] = dhash(handle.convert("RGB"))
            except OSError:
                continue
        inspection = inspect_image(staged, others)
        shutil.copyfile(staged, target)
    sidecar = {
        "schema_version": 1,
        "asset_id": check.key,
        "plant_id": row["plant_id"],
        "display_name": row["display_name"],
        "file": target.name,
        "status": "pending-human-review",
        "backend": result.provider,
        "model": result.model,
        "provider_parameters": result.parameters,
        "usage": result.usage,
        "elapsed_seconds": result.elapsed_seconds,
        "requested_size": size,
        "requested_quality": quality,
        "conditioning": "photographs",
        "generated_at_utc": _now(),
        "prompt_version": spec["prompt_version"],
        "prompt_sections": spec["sections"],
        "prompt": spec["prompt"],
        "prompt_sha256": spec["prompt_sha256"],
        "image_sha256": sha256_file(target),
        "evidence": check.evidence,
        **evidence_snapshot(check),
        "style_reference_sha256": sha256_file(style_reference) if style_reference else None,
        "stages": {
            "evidence_validation": "passed",
            "generation": "completed",
            "automated_inspection": "completed",
            "botanical_comparison": "pending-human",
            "refinement": "none",
            "human_review": "pending",
        },
        "automated_inspection": inspection,
        "editing_history": [],
        "upscaling_history": [],
    }
    _write_json(target.with_suffix(".json"), sidecar)


def reject_candidate(repo: Path, plant_key: str, candidate: str, reviewer: str, reason: str) -> Path:
    """Move a pending candidate (and sidecar) to rejected/, keeping it for audit."""
    if not reviewer.strip() or not reason.strip():
        raise ValueError("reviewer and reason are required")
    source = repo / PENDING / plant_key / f"{candidate}.png"
    meta_path = source.with_suffix(".json")
    if not source.is_file() or not meta_path.is_file():
        raise FileNotFoundError(f"pending candidate not found: {source}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(status="rejected", rejection={"reviewer": reviewer, "reason": reason, "at_utc": _now()})
    meta["stages"]["human_review"] = "rejected"
    destination = repo / REJECTED / plant_key
    destination.mkdir(parents=True, exist_ok=True)
    shutil.move(str(source), destination / source.name)
    _write_json(destination / meta_path.name, meta)
    meta_path.unlink()
    return destination / source.name


def exploratory_prompt(row: dict[str, str]) -> dict:
    """Identity-only prompt for unverified exploratory drafts; no morphology is asserted."""
    import hashlib

    from gardening.illustrations.prompts import OUTPUT_RULES, STYLE

    latin = row.get("latin_name", "").strip()
    subject = f"{row['display_name']} ({latin})" if latin else row["display_name"]
    text = (
        f"Subject: {subject}. Draw one botanically typical specimen of exactly this plant as it "
        "naturally grows, showing only features you are confident are characteristic of it; "
        "when unsure, leave a feature out. Do not invent organs or mix species.\n\n"
        + STYLE + "\n\n" + OUTPUT_RULES
    )
    return {
        "prompt_version": "exploratory-1",
        "prompt": text,
        "prompt_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def generate_exploratory(
    repo: Path, rows: list[dict[str, str]], adapter: Adapter, *, count: int = 1, size: str,
    quality: str = "high", log: Callable[[str], None] = print,
) -> dict[str, int]:
    """Unverified drafts for visual exploration only: stored outside pending_review, never approvable."""
    tally = {"generated": 0, "skipped_existing": 0, "failed": 0}
    for row in rows:
        key = keyify(row["display_name"])
        spec = exploratory_prompt(row)
        for index in range(1, count + 1):
            name = candidate_name(adapter, spec["prompt_version"], index, size, quality)
            target = repo / EXPLORATORY / key / f"{name}.png"
            if target.exists():
                tally["skipped_existing"] += 1
                continue
            try:
                result = adapter.generate(GenerationRequest(spec["prompt"], [], size=size, quality=quality))
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(result.image)
                with Image.open(target) as image:
                    image.verify()
            except (ProviderError, OSError) as error:
                target.unlink(missing_ok=True)
                tally["failed"] += 1
                journal(repo, {"plant_id": row["plant_id"], "candidate": name, "event": "exploratory-failed", "error": str(error)})
                log(f"FAILED {row['plant_id']} {name}: {error}")
                continue
            _write_json(target.with_suffix(".json"), {
                "schema_version": 1,
                "status": "exploratory-unverified-not-approvable",
                "warning": "Generated without verified botanical evidence or reference photographs; not usable as botanical evidence and cannot be approved.",
                "plant_id": row["plant_id"], "display_name": row["display_name"], "latin_name": row.get("latin_name", ""),
                "file": target.name, "backend": result.provider, "model": result.model,
                "provider_parameters": result.parameters, "usage": result.usage,
                "requested_size": size, "requested_quality": quality, "generated_at_utc": _now(),
                "prompt_version": spec["prompt_version"], "prompt": spec["prompt"], "prompt_sha256": spec["prompt_sha256"],
                "image_sha256": sha256_file(target),
                "automated_inspection": inspect_image(target),
            })
            tally["generated"] += 1
            journal(repo, {"plant_id": row["plant_id"], "candidate": name, "event": "exploratory-generated"})
            log(f"GENERATED {row['plant_id']} {name} (EXPLORATORY, unverified)")
    return tally
