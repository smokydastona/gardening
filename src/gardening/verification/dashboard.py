"""Reproducible, read-only automation coverage and review backlog reports."""

from __future__ import annotations

import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

from gardening.assets import audit_assets
from gardening.reporting.repository_inventory import build_inventory
from gardening.research.campaign_report import audit_rows as audit_plant_dossiers
from gardening.validation.calendar_audit import source_text_audit, validate_review_register
from gardening.verification.claim_matrix import claim_outcome

JSON_REPORT = "reports/AUTOMATION_DASHBOARD.json"
MARKDOWN_REPORT = "reports/AUTOMATION_DASHBOARD.md"
POLICY_VERSION = "automation-coverage-v1"
_APPROVED_CALENDAR_DECISIONS = {"VERIFIED", "CORRECTED", "APPROVED"}
_APPROVED_PUBLICATION_STATES = {"APPROVED", "PUBLISHED"}


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _percentage(numerator: int, denominator: int) -> float | None:
    return round(100 * numerator / denominator, 2) if denominator else None


def _source_hashes(repository: Path) -> dict[str, str]:
    sources = (
        "plant_registry.csv",
        "plant_verification_register.csv",
        "botanical_evidence",
        "claims/CLAIM_SOURCES.csv",
        "claims/CLAIM_CATEGORIES.csv",
        "errington_calendar_entries.csv",
        "calendar_actions.csv",
        "Errington BC Zone 8a Planting Calendar.pdf",
        "reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv",
        "educational_figures/figure_manifest.csv",
        "reports/historical_review/REVIEW_MANIFEST.csv",
        "reports/PAGE_VISUAL_QA.json",
        "reports/AI_PAGE_VISUAL_INSPECTION.csv",
        "data/local_climate_evidence.json",
        "reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv",
        "reports/ERRINGTON_FROST_STATISTICS.csv",
        "reports/climate_audit/STATION_ANNUAL_SUMMARY.csv",
    )
    paths: list[Path] = []
    for source in sources:
        path = repository / source
        if path.is_file():
            paths.append(path)
        elif path.is_dir():
            paths.extend(item for item in path.rglob("*") if item.is_file())
    return {
        path.relative_to(repository).as_posix(): _sha256(path)
        for path in sorted(paths)
    }


def _claim_metrics(repository: Path) -> dict[str, Any]:
    rows = _read_csv(repository / "claims/CLAIM_SOURCES.csv")
    outcomes = Counter(claim_outcome(row) for row in rows)
    total = len(rows)
    verified = outcomes["VERIFIED"]
    return {
        "claims": total,
        "verified_claims": verified,
        "disputed_claims": outcomes["DISPUTED"],
        "unresolved_claims": outcomes["UNRESOLVED"],
        "claim_verification_percent": _percentage(verified, total),
        "verification_basis": (
            "The existing claim matrix requires a named reviewer and exact supporting passage; "
            "this is not an automated-verification count."
        ),
    }


def _calendar_queue(repository: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    source_audit = source_text_audit(repository)
    review_audit = validate_review_register(repository)
    rows = _read_csv(repository / "reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv")
    pending = []
    for row in rows:
        decision = row.get("decision", "").strip().upper()
        publication = row.get("publication_status", "").strip().upper()
        if (
            decision not in _APPROVED_CALENDAR_DECISIONS
            or publication not in _APPROVED_PUBLICATION_STATES
        ):
            pending.append(
                {
                    "record_id": row["calendar_entry_id"],
                    "page": row.get("original_page_or_section", ""),
                    "source_text": row.get("original_text", ""),
                    "plant_ids": row.get("plant_ids", ""),
                    "unresolved_reason": row.get("decision_rationale", ""),
                }
            )
    source_summary = source_audit["summary"]
    return (
        {
            "entries": source_summary["entries"],
            "source_transcription_matches": source_summary["matched"],
            "source_transcription_matches_percent": _percentage(
                source_summary["matched"], source_summary["entries"]
            ),
            "source_text_requires_page_review": source_summary["requires_page_review"],
            "source_pdf_sha256": source_summary["source_pdf_sha256"],
            "recommendations_resolved_for_publication": review_audit["summary"][
                "approved_for_publication"
            ],
            "recommendations_unresolved": len(pending),
            "review_register_errors": len(review_audit["errors"]),
            "review_register_summary": review_audit["summary"],
            "source_comparison_is_not_horticultural_verification": True,
        },
        pending,
    )


def _historical_metrics(repository: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    rows = _read_csv(repository / "reports/historical_review/REVIEW_MANIFEST.csv")
    queue = []
    cleared = 0
    for row in rows:
        is_cleared = (
            row.get("identity_decision", "").strip().upper() == "ACCEPTED"
            and row.get("provenance_decision", "").strip().upper() == "ACCEPTED"
            and row.get("licence_decision", "").strip().upper() == "ACCEPTED"
            and row.get("publication_suitability", "").strip().upper() == "APPROVED"
            and all(
                row.get(field, "").strip()
                and row[field].strip().upper() != "UNKNOWN"
                for field in ("creator", "source", "licence")
            )
        )
        if is_cleared:
            cleared += 1
        else:
            queue.append(
                {
                    "record_id": row.get("image_id", ""),
                    "path": row.get("original_path", ""),
                    "unresolved_fields": [
                        field
                        for field in (
                            "identity_decision",
                            "provenance_decision",
                            "licence_decision",
                            "publication_suitability",
                            "creator",
                            "source",
                            "licence",
                        )
                        if not row.get(field, "").strip()
                        or row[field].strip().upper()
                        in {"UNKNOWN", "UNRESOLVED", "PENDING"}
                    ],
                }
            )
    return (
        {
            "records": len(rows),
            "rights_cleared": cleared,
            "rights_cleared_percent": _percentage(cleared, len(rows)),
            "unresolved": len(queue),
            "clearance_requires_documented_identity_provenance_and_licence": True,
        },
        queue,
    )


def _pdf_review_queue(repository: Path) -> list[dict[str, Any]]:
    path = repository / "reports/PAGE_VISUAL_QA.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    queue = []
    for filename, publication in sorted(report.get("publications", {}).items()):
        pdf_path = repository / filename
        current_hash = _sha256(pdf_path) if pdf_path.is_file() else ""
        snapshot_matches = current_hash and publication.get("sha256") == current_hash
        for page in publication.get("pages", []):
            inspected = page.get("inspection") in {"PASS", "FAIL"}
            approved = (
                page.get("final_qa") == "APPROVED"
                and inspected
                and bool(str(page.get("reviewer") or "").strip())
                and bool(str(page.get("review_date") or "").strip())
                and snapshot_matches
            )
            if not approved:
                queue.append(
                    {
                        "record_id": f"{filename}#page-{int(page.get('page', 0)):04d}",
                        "pdf_sha256": current_hash,
                        "qa_snapshot_matches_pdf": bool(snapshot_matches),
                        "rendered": page.get("rendered") is True,
                        "inspection": page.get("inspection", "NOT_INSPECTED"),
                        "final_qa": page.get("final_qa", "NOT_VERIFIED"),
                    }
                )
    return queue


def _nested_value(payload: dict[str, Any], dotted_key: str) -> Any:
    value: Any = payload
    for key in dotted_key.split("."):
        if not isinstance(value, dict):
            return None
        value = value.get(key)
    return value


def _report_snapshot_status(
    repository: Path, inventory_id: str, source_commit: str
) -> dict[str, Any]:
    json_reports = {
        "reports/REPOSITORY_INVENTORY.json": {
            "inventory_id": inventory_id,
            "repository.commit_sha": source_commit,
        },
        "reports/VERIFICATION_AUDIT.json": {
            "repository_inventory_id": inventory_id,
        },
        "reports/PUBLICATION_QA.json": {
            "repository_inventory_id": inventory_id,
        },
        "reports/PAGE_VISUAL_QA.json": {
            "repository_inventory_id": inventory_id,
        },
        "reports/BUILD_STATUS.json": {
            "inventory_id": inventory_id,
            "source_commit": source_commit,
        },
        "publications/manifests/PUBLICATION_REGISTER.json": {
            "inventory_id": inventory_id,
            "source_commit": source_commit,
        },
        "reports/DEPENDENCY_GRAPH.json": {"source_commit": source_commit},
        "reports/REDUNDANCY_AUDIT.json": {"source_commit": source_commit},
    }
    markdown_reports = {
        "reports/IMPLEMENTATION_BASELINE_CURRENT.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "PUBLICATION_QA_REPORT.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "reports/PUBLICATION_QA.md": (f"`{inventory_id}`",),
        "CALENDAR_REVIEW_REPORT.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "ILLUSTRATION_AUDIT.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "PLANT_VERIFICATION_REPORT.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "docs/project/PROJECT_STATUS.md": (
            f"`{source_commit}`",
            f"`{inventory_id}`",
        ),
        "reports/CURRENT_RELEASE_STATUS.md": (
            f"source commit `{source_commit}`",
            f"ID `{inventory_id}`",
        ),
    }
    reports: dict[str, str] = {}
    for relative, expected in json_reports.items():
        path = repository / relative
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            reports[relative] = "MISSING_OR_INVALID"
            continue
        matches = True
        for key, value in expected.items():
            observed = _nested_value(payload, key)
            if key == "source_commit" and isinstance(observed, str):
                observed = observed.strip()
            matches = matches and observed == value
        reports[relative] = "CURRENT" if matches else "STALE"
    for relative, tokens in markdown_reports.items():
        path = repository / relative
        try:
            content = path.read_text(encoding="utf-8")
        except OSError:
            reports[relative] = "MISSING"
            continue
        reports[relative] = "CURRENT" if all(token in content for token in tokens) else "STALE"
    stale = sorted(path for path, status in reports.items() if status != "CURRENT")
    return {
        "expected_inventory_id": inventory_id,
        "expected_source_commit": source_commit,
        "reports_checked": len(reports),
        "reports_current": len(reports) - len(stale),
        "reports_stale_or_missing": len(stale),
        "stale_or_missing_reports": stale,
        "report_status": dict(sorted(reports.items())),
    }


def build_automation_dashboard(repository: Path) -> dict[str, Any]:
    """Build a current coverage report without mutating evidence or approval records."""
    repository = repository.resolve()
    inventory = build_inventory(repository)
    plants = audit_plant_dossiers(repository)
    plant_count = len(plants)
    plant_tiers = Counter(row["evidence_classification"] for row in plants)
    eligible_plants = sum(
        plant_tiers[tier] for tier in ("tier_1", "tier_2")
    )
    plant_assets = audit_assets(repository, "plant")
    figure_assets = audit_assets(repository, "figure")
    figures = _read_csv(repository / "educational_figures/figure_manifest.csv")
    figure_queue = [
        {
            "record_id": row["figure_id"],
            "title": row.get("title", ""),
            "status": row.get("approval_status", ""),
            "source_references": json.loads(row["source_references"] or "[]"),
        }
        for row in figures
        if row.get("approval_status", "").strip().upper()
        not in _APPROVED_PUBLICATION_STATES
    ]
    historical, historical_queue = _historical_metrics(repository)
    calendar, calendar_queue = _calendar_queue(repository)
    claim_metrics = _claim_metrics(repository)
    counts = inventory["counts"]
    pdf_page_queue = _pdf_review_queue(repository)
    input_hashes = _source_hashes(repository)
    for pdf in inventory.get("pdfs", []):
        path = repository / pdf["path"]
        if path.is_file():
            input_hashes[pdf["path"]] = _sha256(path)

    station_path = repository / "reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv"
    frost_path = repository / "reports/ERRINGTON_FROST_STATISTICS.csv"
    annual_path = repository / "reports/climate_audit/STATION_ANNUAL_SUMMARY.csv"
    station_count = len(_read_csv(station_path)) if station_path.is_file() else 0
    frost_rows = len(_read_csv(frost_path)) if frost_path.is_file() else 0
    annual_rows = len(_read_csv(annual_path)) if annual_path.is_file() else 0
    local_climate = json.loads(
        (repository / "data/local_climate_evidence.json").read_text(encoding="utf-8")
    )
    source_commit = inventory.get("repository", {}).get("commit_sha", "")
    report_snapshot = _report_snapshot_status(
        repository, inventory["inventory_id"], source_commit
    )

    pdf_pages = counts["pdf_pages"]
    rendered_pages = counts["pages_rendered_with_valid_preview"]
    human_inspected_pages = counts["pages_visually_inspected_with_valid_preview"]
    ai_screened_pages = counts["pages_ai_screened_with_valid_preview"]
    auto_plant_files = plant_assets.checked_files if not plant_assets.errors else 0
    auto_figure_files = figure_assets.checked_files if not figure_assets.errors else 0

    plant_queue = []
    for plant in plants:
        if plant["evidence_classification"] not in {"tier_1", "tier_2"}:
            reasons = list(dict.fromkeys(plant["blocking_reasons"]))
            plant_queue.append(
                {
                    "record_id": plant["plant_id"],
                    "name": plant["common_name"],
                    "assessment": plant["evidence_classification"],
                    "blocking_reason_count": len(reasons),
                    "blocking_reasons": reasons[:12],
                    "additional_reason_count": max(0, len(reasons) - 12),
                    "evidence_packet": (
                        f"research/candidate_records/{plant['plant_id']}.json"
                    ),
                }
            )

    pdf_queue = []
    if rendered_pages < pdf_pages:
        pdf_queue.append(
            {
                "record_type": "PDF page renders",
                "record_count": pdf_pages - rendered_pages,
                "reason": "A current hash-bound print-resolution preview is missing or invalid.",
            }
        )
    if human_inspected_pages < pdf_pages:
        pdf_queue.append(
            {
                "record_type": "PDF human inspection",
                "record_count": pdf_pages - human_inspected_pages,
                "reason": "Automated screening and rendering are not human inspection.",
            }
        )

    dashboard = {
        "schema_version": 1,
        "policy_version": POLICY_VERSION,
        "source_inventory_id": inventory["inventory_id"],
        "source_commit": source_commit,
        "report_snapshot": report_snapshot,
        "inputs_sha256": dict(sorted(input_hashes.items())),
        "publication_readiness": "NOT_READY",
        "metrics": {
            "plants": {
                "records": plant_count,
                "evidence_tier_counts": {
                    "tier_1": plant_tiers["tier_1"],
                    "tier_2": plant_tiers["tier_2"],
                    "tier_3": plant_tiers["tier_3"],
                    "legacy_human_review": plant_tiers["legacy_human_review"],
                },
                "automatically_evidence_eligible": eligible_plants,
                "automatically_evidence_eligible_percent": _percentage(
                    eligible_plants, plant_count
                ),
                "mechanically_checked_illustration_files": auto_plant_files,
                "illustration_files": plant_assets.record_count,
                "mechanical_file_check_percent": _percentage(
                    auto_plant_files, plant_assets.record_count
                ),
                "approved_illustrations": plant_assets.approved_count,
            },
            "claims": claim_metrics,
            "calendar": calendar,
            "climate": {
                "station_records": station_count,
                "frost_statistic_rows": frost_rows,
                "annual_statistic_rows": annual_rows,
                "source_hardiness_zone_status": local_climate.get(
                    "climate_zone_status", "unknown"
                ),
                "frost_anchor_status": local_climate.get("frost_dates", {}).get(
                    "status", "unknown"
                ),
                "recommendation_calculations_automatically_validated": 0,
                "limitation": (
                    "Station-level observations and computed summaries do not establish "
                    "Errington-specific recommendations; no recommendation calculation is "
                    "recorded as independently validated."
                ),
            },
            "educational_figures": {
                "records": len(figures),
                "mechanically_checked_files": auto_figure_files,
                "mechanical_file_check_percent": _percentage(auto_figure_files, len(figures)),
                "approved": figure_assets.approved_count,
                "awaiting_source_or_scientific_review": len(figure_queue),
            },
            "historical_images": historical,
            "pdf_pages": {
                "documents": counts["pdf_files"],
                "pages": pdf_pages,
                "valid_rendered_previews": rendered_pages,
                "valid_rendered_preview_percent": _percentage(rendered_pages, pdf_pages),
                "hash_bound_ai_screened_pages": ai_screened_pages,
                "ai_screened_percent": _percentage(ai_screened_pages, pdf_pages),
                "human_inspected_pages": human_inspected_pages,
                "human_inspected_percent": _percentage(human_inspected_pages, pdf_pages),
                "ai_flagged_pages": counts["pages_ai_flagged_with_valid_preview"],
                "full_automated_visual_qa_passes": 0,
                "pages_requiring_targeted_review": len(pdf_page_queue),
                "note": (
                    "Rendered pages and partial AI screens are not a complete automated visual "
                    "QA pass or human inspection."
                ),
            },
            "remediation": {
                "automatic_corrections_applied": 0,
                "false_approval_rate_test_corpus": None,
                "false_approval_rate_note": (
                    "Not measured: the repository has no labeled, independently adjudicated "
                    "test corpus from which to estimate a rate."
                ),
            },
        },
        "human_review_backlog": {
            "plant_evidence": plant_queue,
            "calendar_recommendations": calendar_queue,
            "educational_figures": figure_queue,
            "historical_image_rights_and_identity": historical_queue,
            "pdf": pdf_queue,
            "pdf_page_records": pdf_page_queue,
            "record_counts": {
                "plants": len(plant_queue),
                "calendar_entries": len(calendar_queue),
                "educational_figures": len(figure_queue),
                "historical_images": len(historical_queue),
                "pdf_pages_without_human_inspection": pdf_pages - human_inspected_pages,
                "pdf_page_records": len(pdf_page_queue),
            },
        },
        "limits": [
            "Automated evidence assessment is restricted to the documented schema-v1 policy; legacy records are not promoted.",
            "Image file integrity checks do not establish plant identity, anatomy, or artwork quality.",
            "Calendar transcription matches do not verify horticultural recommendations.",
            "AI visual screening is not human review and is not complete across the PDF inventory.",
            "Unresolved evidence, rights, and scientific decisions remain withheld.",
        ],
    }
    return dashboard


def render_markdown(report: dict[str, Any]) -> str:
    metrics = report["metrics"]
    plants = metrics["plants"]
    calendar = metrics["calendar"]
    figures = metrics["educational_figures"]
    history = metrics["historical_images"]
    pages = metrics["pdf_pages"]
    climate = metrics["climate"]
    backlog = report["human_review_backlog"]["record_counts"]
    lines = [
        "# Automated verification and review dashboard",
        "",
        f"- **Publication readiness:** {report['publication_readiness']}",
        f"- **Source commit:** `{report['source_commit']}`",
        f"- **Source inventory:** `{report['source_inventory_id']}`",
        f"- **Related reports current:** {report['report_snapshot']['reports_current']}/{report['report_snapshot']['reports_checked']}",
        f"- **Policy:** `{report['policy_version']}`",
        "",
        "## Measured coverage",
        "",
        "| Area | Current measurement |",
        "|---|---|",
        f"| Plant evidence | {plants['automatically_evidence_eligible']}/{plants['records']} Tier 1/2 ({plants['automatically_evidence_eligible_percent']}%); {plants['evidence_tier_counts']['legacy_human_review']} legacy dossiers |",
        f"| Plant illustration file integrity | {plants['mechanically_checked_illustration_files']}/{plants['illustration_files']} ({plants['mechanical_file_check_percent']}%); {plants['approved_illustrations']} approved |",
        f"| Claim matrix | {metrics['claims']['verified_claims']}/{metrics['claims']['claims']} verified under its named-review policy |",
        f"| Calendar transcription | {calendar['source_transcription_matches']}/{calendar['entries']} text-layer matches ({calendar['source_transcription_matches_percent']}%); {calendar['recommendations_resolved_for_publication']} recommendations publication-approved |",
        f"| Climate | {climate['station_records']} station records; {climate['frost_statistic_rows']} frost and {climate['annual_statistic_rows']} annual statistic rows; recommendation calculations validated: {climate['recommendation_calculations_automatically_validated']} |",
        f"| Educational figures | {figures['mechanically_checked_files']}/{figures['records']} files mechanically checked; {figures['approved']} approved |",
        f"| Historical images | {history['rights_cleared']}/{history['records']} rights-cleared |",
        f"| PDF pages | {pages['valid_rendered_previews']}/{pages['pages']} current renders; {pages['hash_bound_ai_screened_pages']} AI-screened; {pages['human_inspected_pages']} human-inspected |",
        "",
        "## Targeted review backlog",
        "",
        f"- Plant evidence records: {backlog['plants']}",
        f"- Calendar recommendations: {backlog['calendar_entries']}",
        f"- Educational figures: {backlog['educational_figures']}",
        f"- Historical images: {backlog['historical_images']}",
        f"- PDF pages without human inspection: {backlog['pdf_pages_without_human_inspection']}",
        "",
        "The machine-readable JSON contains stable record IDs, unresolved fields, reason text, and SHA-256 digests for the inputs. These are outstanding review items, not approvals or corrections.",
        "",
        f"Related reports stale or missing for this snapshot: {report['report_snapshot']['reports_stale_or_missing']}.",
        "",
        "## Measurement limits",
        "",
        "- Automatic corrections applied: 0.",
        "- False-approval rate: not measured; no labeled, independently adjudicated corpus is available.",
        "- File checks, transcription comparisons, station calculations, and AI screens are reported separately from scientific or human approval.",
        "- The dashboard is a current audit snapshot; it does not retrieve sources or mutate evidence.",
        "",
    ]
    return "\n".join(lines)


def write_dashboard(repository: Path) -> dict[str, Any]:
    repository = repository.resolve()
    report = build_automation_dashboard(repository)
    json_path = repository / JSON_REPORT
    markdown_path = repository / MARKDOWN_REPORT
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    markdown_path.write_text(render_markdown(report), encoding="utf-8")
    return report
