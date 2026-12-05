"""Read-only audits of evidence, candidates and the illustration library.

Nothing here approves, moves or deletes an image; reports only describe state.
"""

from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from gardening.illustrations import manager
from gardening.illustrations.evidence import load_evidence, read_registry
from gardening.illustrations.publication_gate import (
    EXTENSIONS,
    keyify,
    publication_problem,
    sha256_file,
    sha256_json,
)
from gardening.illustrations.quality import (
    comparison_sheet,
    dhash,
    inspect_image,
    mechanical_failures,
)

EVIDENCE_CSV = "reports/BOTANICAL_EVIDENCE_VALIDATION.csv"
EVIDENCE_MD = "reports/BOTANICAL_EVIDENCE_VALIDATION.md"
EVIDENCE_JSON = "reports/BOTANICAL_EVIDENCE_VALIDATION.json"
SOURCE_LINKS_JSON = "reports/BOTANICAL_SOURCE_LINK_CHECK.json"
CANDIDATE_JSON = "plant_illustrations/reports/candidate_audit.json"
CANDIDATE_CSV = "plant_illustrations/reports/candidate_audit.csv"
LIBRARY_CSV = "reports/ILLUSTRATION_LIBRARY_AUDIT.csv"
LIBRARY_MD = "reports/ILLUSTRATION_LIBRARY_AUDIT.md"


def _write_csv(path: Path, rows: list[dict], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def evidence_report(repo: Path, write: bool = True) -> list[dict]:
    owners: dict[str, set[str]] = defaultdict(set)
    checks = []
    for row in read_registry(repo):
        check = load_evidence(repo, row)
        checks.append((row, check))
        for path in check.reference_paths:
            owners[sha256_file(path)].add(check.key)
    rows = []
    for row, check in checks:
        problems = list(check.problems)
        shared = sorted(
            {k for p in check.reference_paths for k in owners[sha256_file(p)] if k != check.key}
        )
        if shared:
            problems.append(f"reference photograph shared with other plants: {', '.join(shared)}")
        refs = (
            check.evidence.get("reference_images", []) if isinstance(check.evidence, dict) else []
        )
        refs = refs if isinstance(refs, list) else []
        rows.append(
            {
                "plant_id": row["plant_id"],
                "display_name": row["display_name"],
                "category": row["category"],
                "eligible_for_generation": "yes" if not problems else "no",
                "evidence_classification": (
                    (check.assessment or {}).get("classification", "legacy_human_review")
                ),
                "evidence_confidence": (check.assessment or {}).get("confidence", ""),
                "evidence_completeness": (check.assessment or {}).get("completeness", ""),
                "publication_eligible": (check.assessment or {}).get("publication_eligible", False),
                "illustration_eligible": (check.assessment or {}).get("illustration_eligible", False),
                "targeted_review_queue": json.dumps(
                    (check.assessment or {}).get("review_queue", []), ensure_ascii=False
                ),
                "reference_photos": len(refs),
                "views": ";".join(sorted({r.get("view", "") for r in refs if isinstance(r, dict)})),
                "blockers": "; ".join(problems),
            }
        )
    if write and rows:
        _write_csv(repo / EVIDENCE_CSV, rows, list(rows[0]))
        reasons = Counter(b for r in rows for b in r["blockers"].split("; ") if b)
        eligible = [r["display_name"] for r in rows if r["eligible_for_generation"] == "yes"]
        lines = [
            "# Botanical evidence validation",
            "",
            f"Plants: {len(rows)}; eligible for candidate generation: {len(eligible)}.",
            "Eligibility authorises generating a *candidate* only; it is not artwork approval.",
            "Tier 1/2 records pass deterministic claim, provenance and rights checks. Name matches and discovery results alone never count.",
            "Artwork remains a candidate until separate botanical, art-direction and publication-rights reviews pass.",
            "",
            "## Eligible plants",
            "",
            *(f"- {name}" for name in eligible),
            *([] if eligible else ["- none"]),
            "",
            "## Most common blockers",
            "",
            *(f"- {count} × {reason}" for reason, count in reasons.most_common(12)),
            "",
            f"Per-plant detail: `{EVIDENCE_CSV}`.",
        ]
        (repo / EVIDENCE_MD).write_text("\n".join(lines) + "\n", encoding="utf-8")
        keys = [r["plant_id"] for r in rows]
        summary = {
            "plants": len(rows),
            "unique_plant_ids": len(set(keys)),
            "eligible_for_generation": len(eligible),
            "tier_1": sum(r["evidence_classification"] == "tier_1" for r in rows),
            "tier_2": sum(r["evidence_classification"] == "tier_2" for r in rows),
            "tier_3": sum(r["evidence_classification"] == "tier_3" for r in rows),
            "blocker_counts": dict(reasons.most_common()),
            "note": "Evidence tiers are automated, deterministic assessments; artwork approval remains a separate human decision.",
        }
        (repo / EVIDENCE_JSON).write_text(
            json.dumps({"summary": summary, "plants": rows}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return rows


def source_links(repo: Path) -> list[dict]:
    """Every source URL recorded in evidence dossiers, with its owning plant and claim."""
    found = []
    for row in read_registry(repo):
        evidence = load_evidence(repo, row).evidence
        for source in (evidence.get("sources") if isinstance(evidence, dict) else None) or []:
            if isinstance(source, dict) and str(source.get("url", "")).strip():
                found.append(
                    {
                        "plant_id": row["plant_id"],
                        "url": source["url"].strip(),
                        "supports": source.get("supports", ""),
                    }
                )
    return found


def check_source_links(repo: Path, head=None, write: bool = True) -> list[dict]:
    """Reachability of recorded source URLs. ``head(url) -> status`` is injectable for tests.

    A reachable link only shows the page exists; it does not show it supports the claim.
    """
    import urllib.error
    import urllib.parse
    import urllib.request

    def default_head(url: str) -> int:
        request = urllib.request.Request(
            url,
            method="HEAD",
            headers={
                "User-Agent": "ErringtonGardening/0.1 (+https://github.com/smokydastona/gardening)"
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=30) as response:
                return response.status
        except urllib.error.HTTPError as error:
            return error.code

    head = head or default_head
    results = []
    for link in source_links(repo):
        parsed = urllib.parse.urlparse(link["url"])
        if parsed.scheme != "https" or not parsed.hostname:
            results.append(
                {**link, "status": "rejected", "detail": "only absolute https URLs are accepted"}
            )
            continue
        try:
            code = head(link["url"])
            results.append(
                {
                    **link,
                    "status": "ok" if 200 <= int(code) < 400 else "broken",
                    "detail": str(code),
                }
            )
        except (OSError, ValueError) as error:
            results.append({**link, "status": "unreachable", "detail": str(error)[:120]})
    if write:
        (repo / SOURCE_LINKS_JSON).write_text(
            json.dumps({"checked": len(results), "results": results}, indent=2) + "\n",
            encoding="utf-8",
        )
    return results


def _images(directory: Path) -> list[Path]:
    if not directory.is_dir():
        return []
    return sorted(p for p in directory.rglob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS)


def candidate_audit(
    repo: Path, *, ocr: bool = False, sheets: bool = True, write: bool = True
) -> list[dict]:
    pending = repo / manager.PENDING
    registry = {keyify(r["display_name"]): r for r in read_registry(repo)}
    hashes: dict[str, int] = {}
    for path in _images(pending):
        try:
            with Image.open(path) as handle:
                hashes[path.relative_to(pending).as_posix()] = dhash(handle.convert("RGB"))
        except OSError:
            continue
    results = []
    for path in _images(pending):
        rel = path.relative_to(pending).as_posix()
        entry = {
            "candidate": rel,
            "plant_key": path.parent.name,
            "problems": [],
            "mechanical_failures": [],
            "approved": False,
        }
        try:
            metadata = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            metadata = None
            entry["problems"].append("missing or unreadable JSON sidecar")
        if metadata is not None:
            if metadata.get("image_sha256") != sha256_file(path):
                entry["problems"].append("image bytes differ from sidecar hash")
            if metadata.get("status") != "pending-human-review":
                entry["problems"].append(f"unexpected status {metadata.get('status')!r}")
            for field in ("prompt", "model", "image_sha256", "evidence_sha256", "art_direction"):
                if not metadata.get(field):
                    entry["problems"].append(f"sidecar lacks {field}")
            row = registry.get(entry["plant_key"])
            if row is None:
                entry["problems"].append("plant is not in the registry")
            else:
                current = load_evidence(repo, row)
                if not current.eligible:
                    entry["problems"].append("evidence no longer eligible")
                else:
                    if metadata.get("evidence_sha256") != sha256_json(current.evidence):
                        entry["problems"].append(
                            "evidence changed since generation (stale candidate)"
                        )
                    if sheets:
                        target = (
                            repo
                            / "plant_illustrations/reports/contact_sheets"
                            / entry["plant_key"]
                            / f"{path.stem}.png"
                        )
                        comparison_sheet(path, current.reference_paths, target, height=600)
                        entry["contact_sheet"] = target.relative_to(repo).as_posix()
        try:
            report = inspect_image(path, {k: v for k, v in hashes.items() if k != rel}, ocr=ocr)
            entry["mechanical_failures"] = mechanical_failures(report)
            entry["native_dimensions"] = report["native_dimensions"]
        except (OSError, ValueError) as error:
            entry["problems"].append(f"image unreadable: {error}")
        entry["requires_botanical_review"] = True
        results.append(entry)
    if write:
        out = repo / CANDIDATE_JSON
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(
            json.dumps(
                {
                    "note": "Audit only. No candidate is approved by this report.",
                    "candidates": results,
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        _write_csv(
            repo / CANDIDATE_CSV,
            [
                {
                    "candidate": r["candidate"],
                    "plant_key": r["plant_key"],
                    "requires_botanical_review": r["requires_botanical_review"],
                    "problems": "; ".join(r["problems"]),
                    "mechanical_failures": "; ".join(r["mechanical_failures"]),
                }
                for r in results
            ],
            [
                "candidate",
                "plant_key",
                "requires_botanical_review",
                "problems",
                "mechanical_failures",
            ],
        )
    return results


def library_audit(repo: Path, write: bool = True) -> list[dict]:
    root = repo / "plant_illustrations"
    known = {keyify(r["display_name"]): r for r in read_registry(repo)}
    loose = [p for p in root.glob("*") if p.is_file() and p.suffix.lower() in EXTENSIONS]
    by_hash: dict[str, list[str]] = defaultdict(list)
    for path in [
        *loose,
        *_images(root / "approved"),
        *_images(root / "concept_candidates"),
        *_images(root / "pending_review"),
    ]:
        by_hash[sha256_file(path)].append(path.relative_to(repo).as_posix())
    rows = []
    for key, row in known.items():
        approved = root / "approved" / f"{key}.png"
        status, notes = manager.plant_status(repo, row)
        pending = root / "pending_review" / key
        rows.append(
            {
                "plant_id": row["plant_id"],
                "display_name": row["display_name"],
                "status": status,
                "approved_image": approved.relative_to(repo).as_posix()
                if approved.is_file()
                else "",
                "approved_sidecar": (
                    "yes" if approved.with_suffix(".json").is_file() else "MISSING"
                )
                if approved.is_file()
                else "",
                "approval_problem": (publication_problem(approved) or "")
                if approved.is_file()
                else "",
                "unreviewed_loose_files": ";".join(p.name for p in loose if keyify(p.stem) == key),
                "pending_candidates": len(list(pending.glob("*.png"))) if pending.is_dir() else 0,
                "missing_illustration": "no" if approved.is_file() else "yes",
                "notes": "; ".join(notes),
            }
        )
    unmatched = sorted(p.name for p in loose if keyify(p.stem) not in known)
    spaced = sorted(p.name for p in loose if " " in p.stem)
    duplicates = {h: paths for h, paths in by_hash.items() if len(paths) > 1}
    if write and rows:
        _write_csv(repo / LIBRARY_CSV, rows, list(rows[0]))
        counts = Counter(r["status"] for r in rows)
        lines = [
            "# Illustration library audit",
            "",
            f"Registry plants: {len(rows)}. Status counts: "
            + ", ".join(f"{k}={v}" for k, v in sorted(counts.items()))
            + ".",
            f"Plants without an approved illustration: {sum(r['missing_illustration'] == 'yes' for r in rows)}.",
            f"Loose image files in `plant_illustrations/`: {len(loose)} (existing artwork is not approved artwork).",
            f"Loose files matching no registry plant: {len(unmatched)}"
            + (f" ({', '.join(unmatched)})" if unmatched else "")
            + ".",
            f"Loose files with spaces instead of stable keys: {len(spaced)}.",
            f"Byte-identical duplicate groups: {len(duplicates)}.",
            *(f"  - {', '.join(paths)}" for paths in duplicates.values()),
            "",
            f"Per-plant detail: `{LIBRARY_CSV}`.",
        ]
        (repo / LIBRARY_MD).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return rows
