"""Resumable, idempotent candidate generation and library status.

Candidates are written to ``plant_illustrations/pending_review/<KEY>/`` with sidecars the
existing human ``approve`` command accepts. This module never writes to the approved
directory and never sets an approval state.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

from PIL import Image

from gardening.illustrations.art_direction.style_references import load_style_reference
from gardening.illustrations.evidence import (
    EvidenceCheck,
    evidence_snapshot,
    load_evidence,
    read_registry,
)
from gardening.illustrations.prompts import PROMPT_VERSION, build_prompt
from gardening.illustrations.providers import Adapter, GenerationRequest, ProviderError
from gardening.illustrations.publication_gate import (
    keyify,
    publication_problem,
    sha256_file,
    sha256_json,
)
from gardening.illustrations.quality import dhash, inspect_image, mechanical_failures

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


def candidate_name(
    adapter: Adapter,
    prompt_version: str,
    index: int,
    size: str,
    quality: str,
    style_id: str = "",
    fingerprint: str = "",
) -> str:
    style = f"-{style_id}" if style_id else ""
    workflow = getattr(adapter, "workflow", None)
    variant = (
        f"-w{sha256_file(workflow)[:8]}"
        if workflow is not None and Path(workflow).is_file()
        else ""
    )
    inputs = f"-i{fingerprint[:8]}" if fingerprint else ""
    base = f"{adapter.provider}-{adapter.model}{variant}-p{prompt_version}{style}{inputs}-{size}-{quality}-{index:02d}"
    return "".join(c if c.isalnum() or c in "-_" else "_" for c in base)


def derive_seed(key: str, fingerprint: str, index: int) -> int:
    """Reproducible seed: the same plant, inputs and candidate index always give the same seed."""
    digest = hashlib.sha256(f"{key}|{fingerprint}|{index}".encode()).digest()
    return int.from_bytes(digest[:4], "big") % 2**31


def input_fingerprint(spec: dict, check: EvidenceCheck, references: list[Path]) -> str:
    """Hash of everything that should trigger regeneration when it changes."""
    return sha256_json(
        {
            "prompt_sha256": spec["prompt_sha256"],
            "evidence": evidence_snapshot(check),
            "references": [sha256_file(p) for p in references],
            "art_direction": spec["art_direction"],
        }
    )


def normalise_master(path: Path) -> None:
    """Re-save as a lossless PNG master with 300 DPI metadata; pixels are never altered."""
    with Image.open(path) as image:
        image.load()
        icc = image.info.get("icc_profile")
        options = {"dpi": (300, 300)}
        if icc:
            options["icc_profile"] = icc
        image.save(path, format="PNG", **options)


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
    rows: Iterable[dict[str, str]],
    plant_ids: list[str] | None = None,
    categories: list[str] | None = None,
) -> list[dict[str, str]]:
    chosen = [
        r
        for r in rows
        if (not plant_ids or r["plant_id"] in plant_ids)
        and (not categories or r["category"] in categories)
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
    style_id: str = "edwardian-watercolour",
    force: bool = False,
    log: Callable[[str], None] = print,
) -> dict[str, int]:
    """Generate ``count`` candidates per eligible plant; existing candidates are skipped."""
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer")
    style_reference_record = load_style_reference(style_reference) if style_reference else None
    tally = {"generated": 0, "skipped_existing": 0, "blocked": 0, "failed": 0}
    try:
        for row in rows:
            key = keyify(row["display_name"])
            check = load_evidence(repo, row)
            if not check.eligible:
                tally["blocked"] += 1
                journal(
                    repo,
                    {"plant_id": row["plant_id"], "event": "blocked", "reasons": check.problems},
                )
                log(f"BLOCKED {row['plant_id']}: {check.problems[0]}")
                continue
            if (repo / APPROVED / f"{key}.png").exists() and not force:
                tally["skipped_existing"] += 1
                log(
                    f"SKIP {row['plant_id']}: approved artwork exists; it is never regenerated automatically"
                )
                continue
            spec = build_prompt(
                check.prompt_evidence,
                row["category"],
                row.get("subcategory", ""),
                has_style_reference=bool(style_reference),
                style_id=style_id,
            )
            references = list(check.reference_paths) + (
                [style_reference] if style_reference else []
            )
            fingerprint = input_fingerprint(spec, check, references)
            earlier = (
                list((repo / PENDING / key).glob("*.json"))
                if (repo / PENDING / key).is_dir()
                else []
            )
            for index in range(1, count + 1):
                name = candidate_name(
                    adapter, PROMPT_VERSION, index, size, quality, style_id, fingerprint
                )
                target = repo / PENDING / key / f"{name}.png"
                if target.exists() or target.with_suffix(".json").exists():
                    tally["skipped_existing"] += 1
                    log(f"SKIP {row['plant_id']} {name}: inputs and configuration unchanged")
                    continue
                if earlier:
                    log(
                        f"REGENERATE {row['plant_id']} {name}: prompt, evidence, references, style or model/workflow changed since earlier candidates (kept)"
                    )
                seed = (
                    derive_seed(key, fingerprint, index) if adapter.spec.capabilities.seed else None
                )
                try:
                    result = adapter.generate(
                        GenerationRequest(
                            spec["prompt"], references, size=size, quality=quality, seed=seed
                        )
                    )
                except ProviderError as error:
                    tally["failed"] += 1
                    journal(
                        repo,
                        {
                            "plant_id": row["plant_id"],
                            "candidate": name,
                            "event": "failed",
                            "error": str(error),
                        },
                    )
                    log(f"FAILED {row['plant_id']} {name}: {error}")
                    continue
                _store_candidate(
                    repo,
                    row,
                    check,
                    spec,
                    result,
                    target,
                    name,
                    style_reference,
                    style_reference_record,
                    size,
                    quality,
                    fingerprint,
                    seed,
                )
                tally["generated"] += 1
                journal(
                    repo, {"plant_id": row["plant_id"], "candidate": name, "event": "generated"}
                )
                log(f"GENERATED {row['plant_id']} {name} (pending human review)")
    except KeyboardInterrupt:
        journal(repo, {"event": "cancelled", "tally": tally})
        log("Cancelled; rerun the same command to resume (finished candidates are skipped).")
        raise
    return tally


def _store_candidate(
    repo,
    row,
    check: EvidenceCheck,
    spec,
    result,
    target: Path,
    name,
    style_reference,
    style_reference_record,
    size,
    quality,
    fingerprint="",
    seed=None,
):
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
        normalise_master(staged)
        inspection = inspect_image(staged, others, ocr=True)
        shutil.copyfile(staged, target)
    failures = mechanical_failures(inspection)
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
        "seed": seed,
        "input_fingerprint_sha256": fingerprint,
        "mechanical_failures": failures,
        "botanical_review_state": "pending-human",
        "prompt_version": spec["prompt_version"],
        "art_direction": spec["art_direction"],
        "prompt_sections": spec["sections"],
        "prompt": spec["prompt"],
        "prompt_sha256": spec["prompt_sha256"],
        "image_sha256": sha256_file(target),
        "evidence": check.evidence,
        **evidence_snapshot(check),
        "style_reference_sha256": sha256_file(style_reference) if style_reference else None,
        "style_reference_rights": style_reference_record,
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


def transform_candidate(
    repo: Path,
    row: dict[str, str],
    candidate: str,
    output_candidate: str,
    adapter: Adapter,
    *,
    operation: str,
    size: str,
    quality: str = "high",
    instructions: str = "",
) -> Path:
    """Create a new pending refinement/upscale candidate without modifying its source."""
    if operation not in {"refinement", "upscaling"}:
        raise ValueError("operation must be refinement or upscaling")
    if not all(
        isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]+", value)
        for value in (candidate, output_candidate)
    ):
        raise ValueError(
            "candidate names may contain only ASCII letters, numbers, hyphens and underscores"
        )
    if operation == "refinement" and (
        not isinstance(instructions, str) or not instructions.strip()
    ):
        raise ValueError("refinement instructions are required")

    key = keyify(row["display_name"])
    folder = repo / PENDING / key
    source = folder / f"{candidate}.png"
    source_metadata_path = source.with_suffix(".json")
    if not source.is_file() or not source_metadata_path.is_file():
        raise FileNotFoundError(f"pending source candidate not found: {source}")
    source_metadata = json.loads(source_metadata_path.read_text(encoding="utf-8"))
    if not isinstance(source_metadata, dict):
        raise ValueError("source candidate metadata must be an object")
    source_digest = sha256_file(source)
    if (
        source_metadata.get("status") != "pending-human-review"
        or source_metadata.get("asset_id") != key
        or source_metadata.get("file") != source.name
        or source_metadata.get("image_sha256") != source_digest
    ):
        raise ValueError("source candidate is not intact and pending human review")
    try:
        with Image.open(source) as source_image:
            if source_image.format != "PNG" or source_image.width >= source_image.height:
                raise ValueError("source candidate must be a portrait PNG")
            source_image.verify()
    except OSError as error:
        raise ValueError(f"source candidate is not a valid image: {error}") from error

    check = load_evidence(repo, row)
    if not check.eligible:
        raise ValueError(f"evidence is no longer eligible: {'; '.join(check.problems)}")
    current_snapshot = evidence_snapshot(check)
    if (
        source_metadata.get("evidence_sha256") != current_snapshot["evidence_sha256"]
        or source_metadata.get("reference_sha256") != current_snapshot["reference_sha256"]
    ):
        raise ValueError(
            "source candidate evidence or reference images changed; regenerate and review"
        )

    art_direction = source_metadata.get("art_direction", {})
    if not isinstance(art_direction, dict):
        raise ValueError("source art_direction metadata must be an object")
    style_id = art_direction.get("style_id", "edwardian-watercolour")
    target = folder / f"{output_candidate}.png"
    sidecar_path = target.with_suffix(".json")
    if target.exists() or sidecar_path.exists():
        raise FileExistsError(f"Candidate already exists: {target}")
    history = source_metadata.get("processing_history", [])
    editing_history = source_metadata.get("editing_history", [])
    upscaling_history = source_metadata.get("upscaling_history", [])
    if not all(isinstance(value, list) for value in (history, editing_history, upscaling_history)):
        raise ValueError("source processing histories must be lists")
    spec = build_prompt(
        check.prompt_evidence,
        row["category"],
        row.get("subcategory", ""),
        style_id=style_id,
    )
    if operation == "refinement":
        request_prompt = (
            f"{spec['prompt']}\n\nREFINEMENT REQUEST: {instructions.strip()}\n"
            "The first reference is the existing candidate. Make only the requested "
            "conservative visual correction when it agrees with reviewed evidence. "
            "Preserve all other evidence-supported structures and the original composition."
        )
    else:
        request_prompt = (
            f"{spec['prompt']}\n\nUPSCALE REQUEST: enlarge the first reference image while "
            "preserving its existing pixels, linework, colour, composition, and botanical "
            "features. Do not add, remove, redraw, reinterpret, or label any plant structure. "
            "The output must be larger than the source in both dimensions."
        )
    references = [source, *check.reference_paths]
    request = GenerationRequest(
        request_prompt,
        references,
        size=size,
        quality=quality,
        output_format="png",
    )
    result = adapter.generate(request)

    with tempfile.TemporaryDirectory(prefix="illustration-transform-", dir=folder) as temp:
        staged = Path(temp) / "candidate.png"
        staged.write_bytes(result.image)
        try:
            with Image.open(staged) as image:
                if image.format != "PNG":
                    raise ValueError("processing output must be a PNG")
                image.verify()
            with Image.open(source) as source_image, Image.open(staged) as result_image:
                source_size = source_image.size
                result_size = result_image.size
                if operation == "upscaling" and not (
                    result_size[0] > source_size[0] and result_size[1] > source_size[1]
                ):
                    raise ValueError(
                        f"upscale output {result_size} is not larger than source {source_size}"
                    )
        except OSError as error:
            raise ValueError(f"processing output is not a valid image: {error}") from error
        inspection = inspect_image(staged)
        shutil.copyfile(staged, target)

    output_digest = sha256_file(target)
    workflow = getattr(adapter, "workflow", None)
    process_record = {
        "operation": operation,
        "at_utc": _now(),
        "source_candidate": source.name,
        "source_image_sha256": source_digest,
        "reference_image_sha256": [sha256_file(path) for path in references],
        "output_image_sha256": output_digest,
        "provider": result.provider,
        "model": result.model,
        "provider_parameters": result.parameters,
        "workflow_sha256": sha256_file(workflow)
        if isinstance(workflow, Path) and workflow.is_file()
        else None,
        "instructions": instructions.strip() if operation == "refinement" else None,
        "requested_size": size,
        "requested_quality": quality,
        "native_detail_dimensions": list(source_size),
        "output_dimensions": list(result_size),
        "detail_provenance": (
            "model-generated resample: pixels beyond the native detail may include invented veins, petals or organs; "
            "this is not evidence of improved botanical accuracy and requires full botanical re-review"
            if operation == "upscaling"
            else "model-edited: every structure must be re-reviewed against the evidence"
        ),
    }
    metadata = dict(source_metadata)
    metadata.pop("annotation", None)
    metadata.update(
        file=target.name,
        status="pending-human-review",
        backend=result.provider,
        model=result.model,
        provider_parameters=result.parameters,
        conditioning="source candidate and evidence photographs",
        processed_at_utc=_now(),
        parent_candidate={"file": source.name, "image_sha256": source_digest},
        art_direction=spec["art_direction"],
        prompt_version=spec["prompt_version"],
        prompt_sections=spec["sections"],
        prompt=request_prompt,
        prompt_sha256=hashlib.sha256(request_prompt.encode("utf-8")).hexdigest(),
        image_sha256=output_digest,
        botanical_review_state="pending-human",
        style_reference_sha256=None,
        style_reference_rights=None,
        **current_snapshot,
        processing_history=[*history, process_record],
        automated_inspection=inspection,
    )
    if operation == "refinement":
        metadata["editing_history"] = [*editing_history, process_record]
    else:
        metadata["upscaling_history"] = [*upscaling_history, process_record]
    stages = dict(metadata.get("stages", {}))
    stages[operation] = "completed"
    stages["human_review"] = "pending"
    metadata["stages"] = stages
    _write_json(sidecar_path, metadata)
    journal(
        repo,
        {
            "plant_id": row["plant_id"],
            "candidate": output_candidate,
            "event": operation,
            "source_candidate": candidate,
            "output_image_sha256": output_digest,
        },
    )
    return target


def reject_candidate(
    repo: Path, plant_key: str, candidate: str, reviewer: str, reason: str
) -> Path:
    """Move a pending candidate (and sidecar) to rejected/, keeping it for audit."""
    if not reviewer.strip() or not reason.strip():
        raise ValueError("reviewer and reason are required")
    source = repo / PENDING / plant_key / f"{candidate}.png"
    meta_path = source.with_suffix(".json")
    if not source.is_file() or not meta_path.is_file():
        raise FileNotFoundError(f"pending candidate not found: {source}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    meta.update(
        status="rejected", rejection={"reviewer": reviewer, "reason": reason, "at_utc": _now()}
    )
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

    from gardening.illustrations.prompts import OUTPUT_RULES

    latin = row.get("latin_name", "").strip()
    subject = f"{row['display_name']} ({latin})" if latin else row["display_name"]
    text = (
        f"Subject: {subject}. Draw one botanically typical specimen of exactly this plant as it "
        "naturally grows, showing only features you are confident are characteristic of it; "
        "when unsure, leave a feature out. Do not invent organs or mix species.\n\n"
        + "Visual treatment only: warm ivory paper, fine graphite and ink, restrained "
        "natural watercolour, and no generated lettering.\n\n" + OUTPUT_RULES
    )
    return {
        "prompt_version": "exploratory-1",
        "prompt": text,
        "prompt_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }


def generate_exploratory(
    repo: Path,
    rows: list[dict[str, str]],
    adapter: Adapter,
    *,
    count: int = 1,
    size: str,
    quality: str = "high",
    log: Callable[[str], None] = print,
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
                result = adapter.generate(
                    GenerationRequest(spec["prompt"], [], size=size, quality=quality)
                )
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(result.image)
                with Image.open(target) as image:
                    image.verify()
            except (ProviderError, OSError) as error:
                target.unlink(missing_ok=True)
                tally["failed"] += 1
                journal(
                    repo,
                    {
                        "plant_id": row["plant_id"],
                        "candidate": name,
                        "event": "exploratory-failed",
                        "error": str(error),
                    },
                )
                log(f"FAILED {row['plant_id']} {name}: {error}")
                continue
            _write_json(
                target.with_suffix(".json"),
                {
                    "schema_version": 1,
                    "status": "exploratory-unverified-not-approvable",
                    "warning": "Generated without verified botanical evidence or reference photographs; not usable as botanical evidence and cannot be approved.",
                    "plant_id": row["plant_id"],
                    "display_name": row["display_name"],
                    "latin_name": row.get("latin_name", ""),
                    "file": target.name,
                    "backend": result.provider,
                    "model": result.model,
                    "provider_parameters": result.parameters,
                    "usage": result.usage,
                    "requested_size": size,
                    "requested_quality": quality,
                    "generated_at_utc": _now(),
                    "prompt_version": spec["prompt_version"],
                    "prompt": spec["prompt"],
                    "prompt_sha256": spec["prompt_sha256"],
                    "image_sha256": sha256_file(target),
                    "automated_inspection": inspect_image(target),
                },
            )
            tally["generated"] += 1
            journal(
                repo,
                {"plant_id": row["plant_id"], "candidate": name, "event": "exploratory-generated"},
            )
            log(f"GENERATED {row['plant_id']} {name} (EXPLORATORY, unverified)")
    return tally
