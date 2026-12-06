"""Build the authoritative, hash-bound repository scope and publication inventory."""

from __future__ import annotations

import csv
import hashlib
import importlib.metadata
import json
import platform
import subprocess
import sys
import tomllib
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from pypdf import PdfReader

from gardening.publishing.encyclopedia_pdf import VERSION as ENCYCLOPEDIA_VERSION
from gardening.validation import calendar_audit, hosted_ci, visual_qa

INVENTORY_PATH = Path("reports/REPOSITORY_INVENTORY.json")
CURRENT_BASELINE_PATH = Path("reports/IMPLEMENTATION_BASELINE_CURRENT.md")
PUBLICATION_QA_PATH = Path("PUBLICATION_QA_REPORT.md")
PROJECT_STATUS_PATH = Path("docs/project/PROJECT_STATUS.md")
PUBLICATION_REGISTER_PATH = Path("publications/manifests/PUBLICATION_REGISTER.json")
BUILD_STATUS_PATH = Path("reports/BUILD_STATUS.json")
HOSTED_CI_STATUS_PATH = hosted_ci.OUT_PATH
CSV_INPUTS = (
    "plant_registry.csv",
    "errington_calendar_entries.csv",
    "plant_verification_register.csv",
    "claims/CLAIM_SOURCES.csv",
    "calendar_review.csv",
    "plant_illustrations/illustration_asset_manifest.csv",
    "plant_illustrations/concept_candidates/candidate_manifest.csv",
    "educational_figures/figure_manifest.csv",
    "reports/historical_review/REVIEW_MANIFEST.csv",
    "reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv",
    "reports/AI_PAGE_VISUAL_INSPECTION.csv",
)
HASH_INPUTS = (
    "SOURCE_SHA256SUMS.txt",
    "data/local_climate_evidence.json",
    "src/gardening/validation/visual_qa.py",
    "src/gardening/validation/hosted_ci.py",
    "src/gardening/validation/pipeline.py",
    "src/gardening/reporting/repository_inventory.py",
    "src/gardening/reporting/project_reports.py",
    "src/gardening/verification/engine.py",
    "src/gardening/verification/dashboard.py",
    "src/gardening/cli.py",
    "scripts/validation/build_dependency_graph.py",
    "scripts/validation/redundancy_audit.py",
    "generate_release_status.py",
    "build_all.py",
    "pyproject.toml",
    "requirements.lock.txt",
)
PACKAGE_NAMES = ("pypdf", "pypdfium2", "Pillow", "reportlab", "pytest")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_csv(root: Path, relative: str) -> list[dict[str, str]]:
    path = root / relative
    if not path.is_file():
        return []
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _git(root: Path, *args: str) -> str:
    result = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=False)
    return result.stdout.strip() if result.returncode == 0 else ""


def _package_versions() -> dict[str, str]:
    versions = {}
    for name in PACKAGE_NAMES:
        try:
            versions[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            continue
    return versions


def _counter(rows: list[dict[str, str]], field: str) -> dict[str, int]:
    return dict(
        sorted(Counter((row.get(field) or "UNSET").strip() or "UNSET" for row in rows).items())
    )


def _asset_hash_summary(root: Path, relative: str) -> dict[str, int]:
    rows = _read_csv(root, relative)
    valid = 0
    duplicate_hashes: Counter[str] = Counter()
    for row in rows:
        filename = (row.get("filename") or "").strip()
        expected = (row.get("sha256") or "").strip().lower()
        path = (root / relative).parent / filename if filename else None
        if (
            path is not None
            and path.is_file()
            and len(expected) == 64
            and _sha256(path) == expected
        ):
            valid += 1
            duplicate_hashes[expected] += 1
    return {
        "records": len(rows),
        "hashes_verified": valid,
        "hashes_missing_or_mismatched": len(rows) - valid,
        "duplicate_hashes": sum(count - 1 for count in duplicate_hashes.values() if count > 1),
    }


def _iso_date(value: str) -> bool:
    try:
        datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return False
    return bool(value.strip())


def _valid_ai_visual_screen(
    row: dict[str, str] | None,
    *,
    filename: str,
    pdf_sha256: str,
    page: dict,
) -> bool:
    if row is None:
        return False
    if (row.get("pdf_filename") or "").strip() not in {filename, Path(filename).name}:
        return False
    expected = {
        "pdf_sha256": pdf_sha256,
        "page_number": str(page.get("page")),
        "preview_filename": str(page.get("preview") or ""),
        "preview_sha256": str(page.get("preview_sha256") or ""),
        "reviewer": "GitHub Copilot (AI)",
        "publication_approval": "NOT_APPROVED",
    }
    if any((row.get(field) or "").strip() != value for field, value in expected.items()):
        return False
    if row.get("inspection_status") not in {
        "PASS_NO_OBVIOUS_ANOMALIES",
        "FAIL_NEEDS_VISUAL_REVIEW",
    }:
        return False
    if not _iso_date(row.get("inspection_date") or ""):
        return False
    return True


def build_inventory(root: Path) -> dict:
    csv_rows = {relative: _read_csv(root, relative) for relative in CSV_INPUTS}
    plants = csv_rows["plant_registry.csv"]
    calendar = csv_rows["errington_calendar_entries.csv"]
    verification = csv_rows["plant_verification_register.csv"]
    claims = csv_rows["claims/CLAIM_SOURCES.csv"]
    calendar_reviews = csv_rows["reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv"]
    plant_assets = csv_rows["plant_illustrations/illustration_asset_manifest.csv"]
    concept_candidates = csv_rows["plant_illustrations/concept_candidates/candidate_manifest.csv"]
    figures = csv_rows["educational_figures/figure_manifest.csv"]
    historical = csv_rows["reports/historical_review/REVIEW_MANIFEST.csv"]
    calendar_review_path = root / "reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv"
    ai_visual_rows = csv_rows["reports/AI_PAGE_VISUAL_INSPECTION.csv"]
    ai_visual_index: dict[tuple[str, str], list[dict[str, str]]] = {}
    publication_paths = {relative for _, relative, _ in visual_qa.PUBLICATIONS}
    paths_by_basename: dict[str, list[str]] = {}
    for path in publication_paths:
        paths_by_basename.setdefault(Path(path).name, []).append(path)
    for row in ai_visual_rows:
        name = (row.get("pdf_filename") or "").strip()
        if name == Path(name).name:
            matches = paths_by_basename.get(name, [])
            path = matches[0] if len(matches) == 1 else None
        else:
            path = name if name in publication_paths else None
        if path is not None:
            key = (path, (row.get("page_number") or "").strip())
            ai_visual_index.setdefault(key, []).append(row)
    calendar_review_audit = (
        calendar_audit.validate_review_register(root)
        if calendar_review_path.is_file()
        else {"errors": [], "summary": {}}
    )
    calendar_review_summary = calendar_review_audit["summary"]

    visual_path = root / visual_qa.OUT_PATH
    visual_report = (
        json.loads(visual_path.read_text(encoding="utf-8")) if visual_path.is_file() else {}
    )
    visual_publications = visual_report.get("publications", {})
    pdfs = []
    total_pdf_pages = 0
    recorded_renders = 0
    valid_renders = 0
    inspected_pages = 0
    approved_pages = 0
    ai_screened_pages = 0
    ai_flagged_pages = 0
    ai_screening_evidence_basis = []
    visual_evidence_basis = []
    for title, relative, role in visual_qa.PUBLICATIONS:
        path = root / relative
        if not path.is_file():
            pdfs.append({"path": relative, "title": title, "role": role, "status": "MISSING"})
            continue
        reader = PdfReader(str(path), strict=False)
        actual_pages = len(reader.pages)
        total_pdf_pages += actual_pages
        record = visual_publications.get(relative, {})
        pages = record.get("pages", [])
        page_records_match = [page.get("page") for page in pages] == list(
            range(1, actual_pages + 1)
        )
        snapshot_matches = (
            record.get("sha256") == _sha256(path)
            and record.get("page_count") == actual_pages
            and page_records_match
        )
        page_evidence = []
        for expected_page, page in enumerate(pages, 1):
            recorded_renders += int(bool(page.get("rendered")))
            valid, _reason = visual_qa._preview_validation(root, page)
            valid = (
                snapshot_matches
                and page.get("page") == expected_page
                and page.get("rendered") is True
                and valid
            )
            attributed_inspection = (
                valid
                and visual_qa._review_attribution_valid(page)
                and page.get("inspection") in {"PASS", "FAIL"}
            )
            valid_renders += int(valid)
            inspected_pages += int(attributed_inspection)
            matching_ai_rows = ai_visual_index.get((relative, str(expected_page)), [])
            ai_row = matching_ai_rows[0] if len(matching_ai_rows) == 1 else None
            ai_screen_valid = valid and _valid_ai_visual_screen(
                ai_row,
                filename=relative,
                pdf_sha256=record.get("sha256", ""),
                page=page,
            )
            ai_screened_pages += int(ai_screen_valid)
            ai_flagged_pages += int(
                ai_screen_valid
                and ai_row is not None
                and ai_row.get("inspection_status") == "FAIL_NEEDS_VISUAL_REVIEW"
            )
            ai_screening_evidence_basis.append(
                {
                    "pdf_filename": relative,
                    "page": expected_page,
                    "screen_valid_for_current_pdf_and_preview": ai_screen_valid,
                    "inspection_status": (
                        ai_row.get("inspection_status") if ai_screen_valid and ai_row else None
                    ),
                    "reviewer": ai_row.get("reviewer") if ai_screen_valid and ai_row else None,
                    "inspection_date": (
                        ai_row.get("inspection_date") if ai_screen_valid and ai_row else None
                    ),
                }
            )
            approved_pages += int(
                attributed_inspection
                and page.get("inspection") == "PASS"
                and page.get("final_qa") == "APPROVED"
                and str(page.get("resolution") or "").upper() in {"RESOLVED", "CLOSED", "NONE"}
            )
            page_evidence.append(
                {
                    "page": page.get("page"),
                    "rendered": page.get("rendered") is True,
                    "preview": page.get("preview"),
                    "preview_sha256": page.get("preview_sha256"),
                    "preview_width_px": page.get("preview_width_px"),
                    "preview_height_px": page.get("preview_height_px"),
                    "render_scale_dpi": page.get("render_scale_dpi"),
                    "preview_valid_for_current_pdf": valid,
                    "inspection": page.get("inspection"),
                    "final_qa": page.get("final_qa"),
                    "resolution": page.get("resolution"),
                    "reviewer": page.get("reviewer"),
                    "review_date": page.get("review_date"),
                    "ai_screening_status": (
                        ai_row.get("inspection_status") if ai_screen_valid and ai_row else None
                    ),
                    "ai_screening_valid_for_current_pdf_and_preview": ai_screen_valid,
                }
            )
        visual_evidence_basis.append(
            {
                "path": relative,
                "pdf_snapshot_matches": snapshot_matches,
                "pages": page_evidence,
            }
        )
        pdfs.append(
            {
                "path": relative,
                "title": title,
                "role": role,
                "status": "PRESENT",
                "page_count": actual_pages,
                "registered_page_count": record.get("page_count"),
                "page_count_matches_register": record.get("page_count") == actual_pages,
                "size_bytes": path.stat().st_size,
                "sha256": _sha256(path),
            }
        )

    source_files = {}
    for relative in (*CSV_INPUTS, *HASH_INPUTS):
        path = root / relative
        if path.is_file():
            source_files[relative] = _sha256(path)
    for relative in (
        "plant_illustrations/concept_candidates/candidate_manifest.csv",
        "educational_figures/figure_manifest.csv",
    ):
        manifest_path = root / relative
        for row in _read_csv(root, relative):
            filename = (row.get("filename") or "").strip()
            if filename:
                asset_path = manifest_path.parent / filename
                if asset_path.is_file():
                    source_files[asset_path.relative_to(root).as_posix()] = _sha256(asset_path)

    inventory_basis = {
        "commit": _git(root, "rev-parse", "HEAD") or "UNAVAILABLE",
        "source_sha256": dict(sorted(source_files.items())),
        "pdfs": [
            {
                key: value
                for key, value in item.items()
                if key in {"path", "status", "page_count", "sha256"}
            }
            for item in pdfs
        ],
        "visual_evidence": visual_evidence_basis,
        "ai_visual_screening_evidence": ai_screening_evidence_basis,
    }
    inventory_id = hashlib.sha256(
        json.dumps(inventory_basis, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()

    historical_approved = sum(
        all(
            (row.get(field) or "").strip().upper() == "ACCEPTED"
            for field in ("identity_decision", "provenance_decision", "licence_decision")
        )
        and (row.get("publication_suitability") or "").strip().upper() == "APPROVED"
        and bool((row.get("reviewer") or "").strip())
        and bool((row.get("review_date") or "").strip())
        for row in historical
    )
    inventory = {
        "schema_version": 1,
        "inventory_id": inventory_id,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "repository": {
            "commit_sha": inventory_basis["commit"],
            "branch": _git(root, "branch", "--show-current") or "DETACHED_OR_UNAVAILABLE",
            "worktree_dirty": bool(_git(root, "status", "--porcelain")),
            "python": sys.version,
            "platform": platform.platform(),
            "dependencies": _package_versions(),
        },
        "source_files_sha256": dict(sorted(source_files.items())),
        "counts": {
            "plants": len(plants),
            "calendar_entries": len(calendar),
            "calendar_review_records": len(calendar_reviews),
            "claim_evidence_records": len(claims),
            "botanical_evidence_files": len(list((root / "botanical_evidence").glob("*.json"))),
            "educational_figures": len(figures),
            "historical_images": len(historical),
            "botanical_asset_manifest_records": len(plant_assets),
            "botanical_asset_approved": sum(
                (row.get("approval_status") or "").strip().casefold() == "approved"
                for row in plant_assets
            ),
            "botanical_concept_candidates": len(concept_candidates),
            "botanical_concept_hashes_verified": _asset_hash_summary(
                root, "plant_illustrations/concept_candidates/candidate_manifest.csv"
            )["hashes_verified"],
            "educational_figures_approved": sum(
                (row.get("approval_status") or "").strip().casefold() == "approved"
                for row in figures
            ),
            "educational_figure_hashes_verified": _asset_hash_summary(
                root, "educational_figures/figure_manifest.csv"
            )["hashes_verified"],
            "historical_images_approved": historical_approved,
            "plants_profile_verified": sum(
                (row.get("profile_status") or "").strip().casefold() == "verified"
                for row in verification
            ),
            "plants_taxonomy_verified": sum(
                (row.get("taxonomy_status") or "").strip().casefold() == "verified"
                for row in verification
            ),
            "calendar_entries_verified": calendar_review_summary.get("verified", 0),
            "calendar_entries_corrected": calendar_review_summary.get("corrected", 0),
            "calendar_entries_rejected": calendar_review_summary.get("rejected", 0),
            "calendar_entries_unresolved": calendar_review_summary.get("unresolved", 0),
            "calendar_entries_reviewed": sum(
                (row.get("reviewer_status") or "").strip().upper() == "REVIEWED"
                for row in calendar_reviews
            ),
            "calendar_entries_approved_for_publication": calendar_review_summary.get(
                "approved_for_publication", 0
            ),
            "calendar_review_audit_errors": len(calendar_review_audit["errors"]),
            "pdf_files": sum(item["status"] == "PRESENT" for item in pdfs),
            "pdf_pages": total_pdf_pages,
            "pages_render_records": recorded_renders,
            "pages_render_records_invalidated": len(
                visual_report.get("invalidated_render_evidence", [])
            ),
            "pages_rendered_with_valid_preview": valid_renders,
            "pages_visually_inspected_with_valid_preview": inspected_pages,
            "pages_approved_with_valid_preview": approved_pages,
            "pages_ai_screened_with_valid_preview": ai_screened_pages,
            "pages_ai_flagged_with_valid_preview": ai_flagged_pages,
            "pages_without_valid_ai_screen": max(0, total_pdf_pages - ai_screened_pages),
            "ai_visual_screen_records": len(ai_visual_rows),
            "ai_visual_screen_records_invalid_or_ambiguous": max(
                0, len(ai_visual_rows) - ai_screened_pages
            ),
        },
        "status_counts": {
            "plant_profiles": _counter(verification, "profile_status"),
            "plant_taxonomy": _counter(verification, "taxonomy_status"),
            "plant_timing": _counter(verification, "timing_status"),
            "calendar_review_decisions": _counter(calendar_reviews, "decision"),
            "calendar_reviewer_status": _counter(calendar_reviews, "reviewer_status"),
            "calendar_publication_status": _counter(calendar_reviews, "publication_status"),
            "calendar_plant_identity_status": _counter(calendar_reviews, "plant_identity_status"),
            "claim_evidence": _counter(claims, "status"),
            "botanical_assets": _counter(plant_assets, "approval_status"),
            "educational_figures": _counter(figures, "approval_status"),
            "historical_identity": _counter(historical, "identity_decision"),
            "historical_provenance": _counter(historical, "provenance_decision"),
            "historical_licence": _counter(historical, "licence_decision"),
            "historical_suitability": _counter(historical, "publication_suitability"),
            "ai_page_visual_screening": _counter(ai_visual_rows, "inspection_status"),
        },
        "pdfs": pdfs,
        "test_results": {
            "status": "NOT_RECORDED_BY_INVENTORY",
            "note": "The inventory does not run tests; test commands and results belong in the implementation report.",
        },
    }
    return inventory


def render_current_baseline(inventory: dict) -> str:
    counts = inventory["counts"]
    repo = inventory["repository"]
    rows = [
        "# Current implementation baseline",
        "",
        f"- **Generated:** {inventory['generated_at_utc']}",
        f"- **Commit:** `{repo['commit_sha']}` ({repo['branch']})",
        f"- **Worktree dirty at inventory:** {repo['worktree_dirty']}",
        f"- **Python:** `{repo['python'].split()[0]}`",
        f"- **Inventory ID:** `{inventory['inventory_id']}`",
        "- **Source SHA-256 manifest:** `reports/REPOSITORY_INVENTORY.json` "
        "(`source_files_sha256`)",
        "",
        "## Scope and verification",
        "",
        "| Measure | Current count |",
        "|---|---:|",
        f"| Plant registry records | {counts['plants']} |",
        f"| Calendar source entries | {counts['calendar_entries']} |",
        f"| Calendar review records | {counts['calendar_review_records']} |",
        f"| Claim evidence rows | {counts['claim_evidence_records']} |",
        f"| Botanical evidence JSON files | {counts['botanical_evidence_files']} |",
        f"| Educational figures | {counts['educational_figures']} |",
        f"| Historical image review records | {counts['historical_images']} |",
        f"| Approved botanical image assets | {counts['botanical_asset_approved']} |",
        f"| Approved educational figures | {counts['educational_figures_approved']} |",
        f"| Approved historical images | {counts['historical_images_approved']} |",
        "",
        "## PDF and visual-QA inventory",
        "",
        f"**{counts['pdf_files']} PDFs; {counts['pdf_pages']} pages total; "
        f"{counts['pages_rendered_with_valid_preview']} pages have a current, hash-verified "
        f"300-DPI preview; {counts['pages_visually_inspected_with_valid_preview']} visually inspected; "
        f"{counts['pages_approved_with_valid_preview']} approved.**",
        "",
        f"AI-only anomaly screen: {counts['pages_ai_screened_with_valid_preview']} pages "
        f"hash-bound to the current PDF and preview; "
        f"{counts['pages_ai_flagged_with_valid_preview']} flagged for follow-up; "
        f"{counts['pages_without_valid_ai_screen']} pages lack a valid AI screen. This does not "
        "count as human inspection or approval.",
        "",
        "A `rendered` flag without an existing preview, matching SHA-256, recorded dimensions, and "
        "print-scale resolution is not counted as successfully rendered.",
        "",
        "| PDF | Role | Pages | SHA-256 |",
        "|---|---|---:|---|",
    ]
    rows.extend(
        f"| `{pdf['path']}` | {pdf['role']} | {pdf.get('page_count', 'MISSING')} | "
        f"`{pdf.get('sha256', 'MISSING')}` |"
        for pdf in inventory["pdfs"]
    )
    rows.extend(
        [
            "",
            "## Prior page-count discrepancy",
            "",
            "The historical `reports/IMPLEMENTATION_BASELINE.md` recorded 1,940 pages at commit "
            "`0d3b9ef`. This inventory records "
            f"{counts['pdf_pages']} pages across {counts['pdf_files']} tracked PDFs "
            f"({counts['pdf_pages'] - 1940:+} pages relative to that snapshot). Component PDFs "
            "and the combined reader edition are counted as separate deliverables, so their "
            "shared content is represented in each file's page count. The earlier total remains "
            "the count for its historical snapshot.",
            "",
            "This file is generated from `reports/REPOSITORY_INVENTORY.json`; do not edit it manually.",
            "",
        ]
    )
    return "\n".join(rows)


def render_publication_qa_report(inventory: dict) -> str:
    counts = inventory["counts"]
    repository = inventory["repository"]
    status_counts = inventory["status_counts"]
    lines = [
        "# Current publication QA status",
        "",
        "**Release decision: NOT_READY.** Automated build and render evidence do not imply",
        "scientific verification, rights clearance, or human visual approval.",
        "",
        f"- Generated UTC: `{inventory['generated_at_utc']}`",
        f"- Branch: `{repository['branch']}`",
        f"- Source commit: `{repository['commit_sha']}`",
        f"- Worktree dirty when generated: `{repository['worktree_dirty']}`",
        f"- Inventory ID: `{inventory['inventory_id']}`",
        "- Authoritative inventory: `reports/REPOSITORY_INVENTORY.json`",
        "",
        "## Current scope and gates",
        "",
        "| Gate | Current evidence | Status |",
        "|---|---|---|",
        f"| Plant registry | {counts['plants']} records; "
        f"{counts['plants_profile_verified']} profiles and "
        f"{counts['plants_taxonomy_verified']} taxonomies verified | BLOCKED |",
        f"| Calendar | {counts['calendar_entries']} source entries; "
        f"{counts['calendar_entries_verified']} verified, "
        f"{counts['calendar_entries_corrected']} corrected, "
        f"{counts['calendar_entries_unresolved']} unresolved; "
        f"{counts['calendar_entries_reviewed']} reviewed; "
        f"{counts['calendar_entries_approved_for_publication']} approved for publication; "
        f"{counts['calendar_review_audit_errors']} audit errors | BLOCKED |",
        f"| Botanical artwork | {counts['botanical_concept_candidates']} candidates; "
        f"{counts['botanical_asset_approved']} approved | BLOCKED |",
        f"| Educational figures | {counts['educational_figures']} figures; "
        f"{counts['educational_figures_approved']} approved | BLOCKED |",
        f"| Historical-image rights | {counts['historical_images']} records; "
        f"{counts['historical_images_approved']} approved | BLOCKED |",
        f"| PDF rendering and inspection | {counts['pdf_pages']} pages across "
        f"{counts['pdf_files']} PDFs; {counts['pages_rendered_with_valid_preview']} "
        f"hash-verified renders; {counts['pages_visually_inspected_with_valid_preview']} "
        f"human-inspected; {counts['pages_approved_with_valid_preview']} approved; "
        f"{counts['pages_ai_screened_with_valid_preview']} AI-screened, "
        f"{counts['pages_ai_flagged_with_valid_preview']} AI flags, "
        f"{counts['pages_without_valid_ai_screen']} not AI-screened | BLOCKED |",
        "",
        "Calendar status counts are recorded as follows:",
        "",
        f"- Decisions: `{json.dumps(status_counts['calendar_review_decisions'], sort_keys=True)}`",
        f"- Reviewer status: `{json.dumps(status_counts['calendar_reviewer_status'], sort_keys=True)}`",
        f"- Publication status: `{json.dumps(status_counts['calendar_publication_status'], sort_keys=True)}`",
        f"- Plant identity: `{json.dumps(status_counts['calendar_plant_identity_status'], sort_keys=True)}`",
        "",
        "## Publication files",
        "",
        "| PDF | Role | Pages | SHA-256 |",
        "|---|---|---:|---|",
    ]
    lines.extend(
        f"| `{pdf['path']}` | {pdf['role']} | {pdf.get('page_count', 'MISSING')} | "
        f"`{pdf.get('sha256', 'MISSING')}` |"
        for pdf in inventory["pdfs"]
    )
    lines.extend(
        [
            "",
            "## Source and verification provenance",
            "",
            "The following protected source and implementation inputs are hashed in the",
            "machine-readable inventory:",
            "",
        ]
    )
    lines.extend(
        f"- `{path}` — SHA-256 `{digest}`"
        for path, digest in inventory["source_files_sha256"].items()
    )
    lines.extend(
        [
            "",
            "Automated tests are not run or asserted by this inventory generator. Consult the",
            "test runner and hosted CI runs for the exact commit before release. Human botanical,",
            "calendar, rights, editorial, accessibility, and page-by-page visual review remain",
            "separate gates; this report does not mark them complete.",
            "",
        ]
    )
    return "\n".join(lines)


def _read_json(root: Path, relative: Path) -> dict:
    path = root / relative
    if not path.is_file():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _project_version(root: Path) -> str:
    if not (root / "pyproject.toml").is_file():
        return "UNVERSIONED"
    with (root / "pyproject.toml").open("rb") as handle:
        return tomllib.load(handle)["project"]["version"]


def render_publication_register(root: Path, inventory: dict) -> dict:
    """Render a publication register without inferring human or editorial approval."""
    visual_report = _read_json(root, visual_qa.OUT_PATH)
    visual_publications = visual_report.get("publications", {})
    qa_report = _read_json(root, Path("reports/PUBLICATION_QA.json"))
    qa_publications = qa_report.get("publications", {})
    version = _project_version(root)
    build_status = _read_json(root, BUILD_STATUS_PATH)
    source_commit = inventory["repository"]["commit_sha"]
    build_matches = (
        build_status.get("status") == "PASS"
        and build_status.get("source_commit") == source_commit
        and build_status.get("inventory_id") == inventory["inventory_id"]
    )
    build_date = (
        build_status.get("completed_at_utc") if build_matches else inventory["generated_at_utc"]
    )
    publications = []
    for pdf in inventory["pdfs"]:
        relative = pdf["path"]
        visual = visual_publications.get(relative, {})
        pages = visual.get("pages", [])
        snapshot_matches = (
            visual.get("sha256") == pdf.get("sha256")
            and visual.get("page_count") == pdf.get("page_count")
            and len(pages) == pdf.get("page_count")
        )
        valid_renders = 0
        human_inspections = 0
        approved_pages = 0
        if snapshot_matches:
            for page in pages:
                rendered, _reason = visual_qa._preview_validation(root, page)
                rendered = rendered and page.get("rendered") is True
                valid_renders += int(rendered)
                inspected = (
                    rendered
                    and visual_qa._review_attribution_valid(page)
                    and page.get("inspection") in {"PASS", "FAIL"}
                )
                human_inspections += int(inspected)
                approved_pages += int(
                    inspected
                    and page.get("inspection") == "PASS"
                    and page.get("final_qa") == "APPROVED"
                    and str(page.get("resolution") or "").upper() in {"RESOLVED", "CLOSED", "NONE"}
                )
        page_count = pdf.get("page_count", 0)
        role = pdf["role"]
        publication_qa = qa_publications.get(relative, qa_publications.get(Path(relative).name, {}))
        structural_valid = (
            pdf.get("status") == "PRESENT"
            and pdf.get("page_count_matches_register") is True
            and publication_qa.get("broken_link_count", 0) == 0
        )
        generated_publication = role in {
            "component",
            "primary reader edition",
            "internal review artifact",
        } and not relative.startswith("reports/")
        metadata_valid = False
        if pdf.get("status") == "PRESENT" and generated_publication:
            metadata = PdfReader(str(root / relative), strict=True).metadata
            metadata_valid = bool(metadata and metadata.title and metadata.author)
        publications.append(
            {
                "filename": relative,
                "role": role,
                "version": version if generated_publication else "UNVERSIONED",
                "build_date_utc": build_date if generated_publication else None,
                "source_commit": source_commit if generated_publication else None,
                "sha256": pdf.get("sha256"),
                "page_count": page_count,
                "pdf_metadata_validation": (
                    "PASS"
                    if metadata_valid
                    else "FAIL"
                    if generated_publication and pdf.get("status") == "PRESENT"
                    else "NOT_APPLICABLE"
                ),
                "structural_validation": ("PASS" if structural_valid else "FAIL"),
                "visual_qa_status": (
                    "PASS"
                    if page_count and valid_renders == page_count
                    else "PENDING"
                    if valid_renders
                    else "NOT_VERIFIED"
                ),
                "rendered_pages": valid_renders,
                "human_inspection_status": (
                    "PASS"
                    if page_count and human_inspections == page_count
                    else "PENDING"
                    if human_inspections
                    else "NOT_VERIFIED"
                ),
                "human_inspected_pages": human_inspections,
                "publication_approval_status": (
                    "APPROVED" if page_count and approved_pages == page_count else "NOT_APPROVED"
                ),
            }
        )
    return {
        "schema_version": 1,
        "generated_at_utc": inventory["generated_at_utc"],
        "source_commit": source_commit,
        "inventory_id": inventory["inventory_id"],
        "publications": publications,
    }


def render_project_status(root: Path, inventory: dict) -> str:
    counts = inventory["counts"]
    repository = inventory["repository"]
    build_status = _read_json(root, BUILD_STATUS_PATH)
    ci_report = _read_json(root, HOSTED_CI_STATUS_PATH)
    source_commit = repository["commit_sha"]
    build_is_current = (
        build_status.get("status") == "PASS"
        and build_status.get("source_commit") == source_commit
        and build_status.get("inventory_id") == inventory["inventory_id"]
    )
    ci_passed = hosted_ci.validate_evidence(
        ci_report, repository["branch"], source_commit, not repository["worktree_dirty"]
    )["ready"]
    botanical_complete = (
        counts["botanical_asset_manifest_records"] > 0
        and counts["botanical_asset_approved"] == counts["botanical_asset_manifest_records"]
    )
    figures_complete = (
        counts["educational_figures"] > 0
        and counts["educational_figures_approved"] == counts["educational_figures"]
    )
    blockers = [
        (
            "Botanical profile and taxonomy verification",
            counts["plants_profile_verified"] < counts["plants"],
        ),
        (
            "Calendar review and recommendation resolution",
            counts["calendar_entries_unresolved"] > 0,
        ),
        (
            "Botanical illustration review and approval",
            not botanical_complete,
        ),
        (
            "Educational figure review and approval",
            not figures_complete,
        ),
        (
            "Human inspection of publication pages",
            counts["pages_visually_inspected_with_valid_preview"] < counts["pdf_pages"],
        ),
        (
            "Successful hosted CI on this commit",
            not ci_passed,
        ),
    ]
    latest_build = (
        f"PASS — {build_status.get('completed_at_utc')} on `{source_commit}`"
        if build_is_current
        else "NOT VERIFIED — no successful build attestation matches this source commit and inventory"
    )
    latest_ci = (
        f"PASS — commit `{source_commit}`"
        if ci_passed
        else "NOT VERIFIED — no valid hosted CI attestation for this clean source snapshot"
    )
    handbook = next(
        (
            pdf
            for pdf in inventory["pdfs"]
            if pdf["path"] == "Errington_Complete_Gardening_Handbook.pdf"
        ),
        {},
    )
    lines = [
        "# Project status",
        "",
        "This dashboard is generated from `reports/REPOSITORY_INVENTORY.json`, the build and hosted-CI attestations,",
        "and the current source registers. Regenerate it with `python3.12 build_all.py`.",
        "",
        f"- **Branch / source commit:** `{repository['branch']}` / `{source_commit}`",
        f"- **Inventory ID:** `{inventory['inventory_id']}`",
        f"- **Inventory generated:** `{inventory['generated_at_utc']}`",
        f"- **Latest successful build:** {latest_build}",
        f"- **Latest hosted CI:** {latest_ci}",
        f"- **Handbook:** `{handbook.get('path', 'NOT FOUND')}` — {handbook.get('page_count', 'NOT VERIFIED')} pages,",
        f"  SHA-256 `{handbook.get('sha256', 'NOT VERIFIED')}`; edition version `{ENCYCLOPEDIA_VERSION}`",
        "",
        "## Evidence and publication state",
        "",
        "| Measure | Count | Status |",
        "|---|---:|---|",
        f"| Plant records | {counts['plants']} | PASS — records retained |",
        f"| Verified plant profiles | {counts['plants_profile_verified']} / {counts['plants']} | "
        f"{'PASS' if counts['plants_profile_verified'] == counts['plants'] else 'PENDING'} |",
        f"| Calendar entries | {counts['calendar_entries']} | PASS — source records retained |",
        f"| Resolved calendar entries | {counts['calendar_entries'] - counts['calendar_entries_unresolved']} / "
        f"{counts['calendar_entries']} | "
        f"{'PASS' if counts['calendar_entries_unresolved'] == 0 else 'PENDING'} |",
        f"| Approved botanical illustrations | {counts['botanical_asset_approved']} / "
        f"{counts['botanical_asset_manifest_records']} | "
        f"{'PASS' if botanical_complete else 'NOT APPROVED'} |",
        f"| Educational figures | {counts['educational_figures']} | PASS — records retained |",
        f"| Approved educational figures | {counts['educational_figures_approved']} / "
        f"{counts['educational_figures']} | "
        f"{'PASS' if figures_complete else 'NOT APPROVED'} |",
        f"| Historical image records | {counts['historical_images']} | PASS — review records retained |",
        f"| Human-inspected publication pages | {counts['pages_visually_inspected_with_valid_preview']} / "
        f"{counts['pdf_pages']} | "
        f"{'PASS' if counts['pages_visually_inspected_with_valid_preview'] == counts['pdf_pages'] else 'PENDING'} |",
        f"| Current hash-verified renders | {counts['pages_rendered_with_valid_preview']} / "
        f"{counts['pdf_pages']} | "
        f"{'PASS' if counts['pages_rendered_with_valid_preview'] == counts['pdf_pages'] else 'PENDING'} |",
        "",
        "## Outstanding blockers",
        "",
        f"**{sum(is_open for _, is_open in blockers)} outstanding blocker categories.**",
        "",
    ]
    lines.extend(
        f"- **{'PENDING' if is_open else 'PASS'}:** {label}" for label, is_open in blockers
    )
    lines.extend(
        [
            "",
            "A build or structural PDF validation does not establish scientific accuracy, rights clearance, human visual",
            "inspection, or publication approval. AI screening and rendered previews are not human review.",
            "",
            f"Machine-readable publication register: `{PUBLICATION_REGISTER_PATH.as_posix()}`.",
            "",
        ]
    )
    return "\n".join(lines)


def write_inventory(root: Path) -> dict:
    inventory = build_inventory(root)
    output = root / INVENTORY_PATH
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(
        json.dumps(inventory, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    (root / CURRENT_BASELINE_PATH).write_text(render_current_baseline(inventory), encoding="utf-8")
    (root / PUBLICATION_QA_PATH).write_text(
        render_publication_qa_report(inventory), encoding="utf-8"
    )
    status_path = root / PROJECT_STATUS_PATH
    status_path.parent.mkdir(parents=True, exist_ok=True)
    status_path.write_text(render_project_status(root, inventory), encoding="utf-8")
    register = render_publication_register(root, inventory)
    register_path = root / PUBLICATION_REGISTER_PATH
    register_path.parent.mkdir(parents=True, exist_ok=True)
    register_path.write_text(
        json.dumps(register, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return inventory


def record_successful_build(root: Path) -> dict:
    """Record a successful full build after all build steps have completed."""
    inventory = _read_json(root, INVENTORY_PATH)
    if not inventory:
        raise FileNotFoundError(root / INVENTORY_PATH)
    handbook = next(
        (
            pdf
            for pdf in inventory["pdfs"]
            if pdf["path"] == "Errington_Complete_Gardening_Handbook.pdf"
        ),
        None,
    )
    if handbook is None or handbook.get("status") != "PRESENT":
        raise ValueError("A successful build must include the complete handbook.")
    status = {
        "status": "PASS",
        "completed_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_commit": _git(root, "rev-parse", "HEAD") or "UNAVAILABLE",
        "worktree_dirty": bool(_git(root, "status", "--porcelain")),
        "inventory_id": inventory["inventory_id"],
        "handbook_sha256": handbook["sha256"],
    }
    (root / BUILD_STATUS_PATH).write_text(
        json.dumps(status, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    (root / PROJECT_STATUS_PATH).write_text(
        render_project_status(root, inventory), encoding="utf-8"
    )
    register = render_publication_register(root, inventory)
    register_path = root / PUBLICATION_REGISTER_PATH
    register_path.parent.mkdir(parents=True, exist_ok=True)
    register_path.write_text(
        json.dumps(register, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return status


def main() -> None:
    from gardening.config import find_repository_root

    root = find_repository_root(__file__)
    inventory = write_inventory(root)
    print(
        f"Wrote {INVENTORY_PATH} ({inventory['counts']['plants']} plants, "
        f"{inventory['counts']['calendar_entries']} calendar entries, "
        f"{inventory['counts']['pdf_pages']} PDF pages)."
    )


if __name__ == "__main__":
    main()
