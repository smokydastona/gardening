from pathlib import Path

from pypdf import PdfReader

from gardening.validation.visual_qa import PUBLICATIONS
from gardening.verification.dashboard import (
    _report_snapshot_status,
    build_automation_dashboard,
)

REPOSITORY = Path(__file__).resolve().parents[2]


def test_dashboard_measures_coverage_without_promoting_integrity_to_approval():
    report = build_automation_dashboard(REPOSITORY)
    metrics = report["metrics"]

    assert report["publication_readiness"] == "NOT_READY"
    assert len(report["source_commit"]) == 40
    assert metrics["plants"]["records"] == 137
    assert metrics["plants"]["automatically_evidence_eligible"] == 0
    assert metrics["plants"]["mechanically_checked_illustration_files"] == 137
    assert metrics["plants"]["approved_illustrations"] == 0
    assert metrics["claims"]["claims"] == 23
    assert metrics["claims"]["verified_claims"] == 0
    assert metrics["calendar"]["entries"] == 359
    assert metrics["calendar"]["recommendations_resolved_for_publication"] == 0
    assert metrics["climate"]["recommendation_calculations_automatically_validated"] == 0
    assert metrics["educational_figures"]["records"] == 57
    assert metrics["educational_figures"]["mechanically_checked_files"] == 57
    assert metrics["educational_figures"]["approved"] == 0
    assert metrics["historical_images"]["records"] == 70
    assert metrics["historical_images"]["rights_cleared"] == 0
    assert metrics["pdf_pages"]["pages"] == sum(
        len(PdfReader(REPOSITORY / filename).pages) for _, filename, _ in PUBLICATIONS
    )
    assert metrics["pdf_pages"]["human_inspected_pages"] == 0
    assert metrics["pdf_pages"]["full_automated_visual_qa_passes"] == 0
    assert metrics["remediation"]["automatic_corrections_applied"] == 0
    assert metrics["remediation"]["false_approval_rate_test_corpus"] is None


def test_dashboard_targets_each_unresolved_calendar_and_plant_record():
    report = build_automation_dashboard(REPOSITORY)
    backlog = report["human_review_backlog"]

    assert len(backlog["plant_evidence"]) == 137
    assert len(backlog["calendar_recommendations"]) == 359
    assert len(backlog["educational_figures"]) == 57
    assert len(backlog["historical_image_rights_and_identity"]) == 70
    assert backlog["calendar_recommendations"][0]["record_id"] == "CAL-0001"
    assert backlog["calendar_recommendations"][0]["page"]
    assert backlog["plant_evidence"][0]["record_id"].startswith("plant-")
    assert "Errington BC Zone 8a Planting Calendar.pdf" in report["inputs_sha256"]


def test_report_snapshot_status_distinguishes_current_stale_and_missing(tmp_path):
    inventory_id = "inventory-current"
    source_commit = "commit-current"
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports/REPOSITORY_INVENTORY.json").write_text(
        '{"inventory_id":"inventory-current","repository":{"commit_sha":"commit-current"}}',
        encoding="utf-8",
    )
    (tmp_path / "reports/VERIFICATION_AUDIT.json").write_text(
        '{"repository_inventory_id":"inventory-old"}',
        encoding="utf-8",
    )

    status = _report_snapshot_status(tmp_path, inventory_id, source_commit)

    assert status["report_status"]["reports/REPOSITORY_INVENTORY.json"] == "CURRENT"
    assert status["report_status"]["reports/VERIFICATION_AUDIT.json"] == "STALE"
    assert status["report_status"]["reports/PUBLICATION_QA.json"] == "MISSING_OR_INVALID"
    assert status["reports_current"] == 1
    assert status["reports_stale_or_missing"] == status["reports_checked"] - 1
