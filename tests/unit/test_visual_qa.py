from __future__ import annotations

import json
from pathlib import Path

from pypdf import PdfWriter

from gardening.validation import visual_qa


def _write_pdf(path: Path, page_count: int = 1) -> None:
    writer = PdfWriter()
    for _ in range(page_count):
        writer.add_blank_page(width=612, height=792)
    with path.open("wb") as handle:
        writer.write(handle)


def test_visual_qa_inventory_binds_every_current_pdf_page_without_approving_it(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)

    report = visual_qa.write_report(tmp_path)
    result = visual_qa.validate_report(tmp_path)

    assert report["status"] == "INCOMPLETE"
    expected_count = len(visual_qa.PUBLICATIONS)
    assert len(report["publications"]) == expected_count
    assert result["errors"] == []
    assert result["summary"] == {
        "publications": expected_count,
        "pages": expected_count,
        "pages_inspected": 0,
        "ready": False,
    }
    handbook = report["publications"]["Errington_Complete_Gardening_Handbook.pdf"]
    assert handbook["intended_paper_size"] == "NOT_RECORDED"
    assert handbook["pages"][0]["media_box"]["width_inches"] == 8.5
    assert (
        report["publications"]["Errington_Educational_Figure_Review.pdf"]["role"]
        == "internal review artifact"
    )


def test_visual_qa_inventory_detects_pdf_changes_after_snapshot(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    visual_qa.write_report(tmp_path)
    _write_pdf(tmp_path / visual_qa.PUBLICATIONS[0][1], page_count=2)

    result = visual_qa.validate_report(tmp_path)

    assert any("PDF hash differs" in error for error in result["errors"])
    assert any("page count differs" in error for error in result["errors"])


def test_visual_qa_refresh_preserves_matching_reviews_and_archives_reviewed_old_pages(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    visual_qa.write_report(tmp_path)
    report_path = tmp_path / visual_qa.OUT_PATH
    report = json.loads(report_path.read_text(encoding="utf-8"))
    filename = visual_qa.PUBLICATIONS[0][1]
    page = report["publications"][filename]["pages"][0]
    page.update(
        rendered=True,
        render_scale_dpi=300,
        inspection="PASS",
        final_qa="APPROVED",
        reviewer="Qualified reviewer",
        review_date="2026-01-15",
    )
    report_path.write_text(json.dumps(report), encoding="utf-8")

    refreshed = visual_qa.write_report(tmp_path)
    assert refreshed["publications"][filename]["pages"][0]["reviewer"] == "Qualified reviewer"
    _write_pdf(tmp_path / filename, page_count=2)
    changed = visual_qa.write_report(tmp_path)

    assert changed["publications"][filename]["pages"][0]["final_qa"] == "NOT_VERIFIED"
    archived = next(
        snapshot for snapshot in changed["superseded_snapshots"]
        if snapshot["filename"] == filename
    )
    assert archived["pages_with_review_evidence"][0]["reviewer"] == "Qualified reviewer"


def test_visual_qa_does_not_archive_stale_pending_placeholders_as_reviews(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    report = visual_qa.write_report(tmp_path)
    filename = visual_qa.PUBLICATIONS[0][1]
    page = report["publications"][filename]["pages"][0]
    page["inspection"] = "not inspected"
    page["issues"] = "full print-size review pending"
    report_path = tmp_path / visual_qa.OUT_PATH
    report_path.write_text(json.dumps(report), encoding="utf-8")
    _write_pdf(tmp_path / filename, page_count=2)

    refreshed = visual_qa.write_report(tmp_path)

    assert refreshed["superseded_snapshots"] == []
