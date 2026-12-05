from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest
from PIL import Image
from pypdf import PdfWriter

from gardening.validation import visual_qa

TRACKED_PDF_PATHS = {
    "Errington BC Zone 8a Planting Calendar.pdf",
    "Errington_Complete_Gardening_Handbook.pdf",
    "publications/components/Errington_Botanical_Illustration_Collection.pdf",
    "publications/components/Errington_Educational_Figure_Collection.pdf",
    "publications/components/Errington_Gardening_Encyclopedia.pdf",
    "publications/components/Errington_Illustrated_Plant_Directory.pdf",
    "publications/components/Errington_Monthly_Gardening_Guide.pdf",
    "publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf",
    "publications/review/Errington_Educational_Figure_Review.pdf",
    "publications/review/Errington_Image_Review_Checklist.pdf",
    "reports/historical_review/CONTACT_SHEET.pdf",
}
ROOT = Path(__file__).resolve().parents[2]


def _write_pdf(path: Path, page_count: int = 1) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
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
        "pages_rendered": 0,
        "pages_inspected": 0,
        "ready": False,
    }
    handbook = report["publications"]["Errington_Complete_Gardening_Handbook.pdf"]
    assert handbook["intended_paper_size"] == "NOT_RECORDED"
    assert handbook["pages"][0]["media_box"]["width_inches"] == 8.5
    assert (
        report["publications"]["publications/review/Errington_Educational_Figure_Review.pdf"][
            "role"
        ]
        == "internal review artifact"
    )
    assert {item[1] for item in visual_qa.PUBLICATIONS} == TRACKED_PDF_PATHS
    assert (
        "publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf"
        in report["publications"]
    )
    assert "Errington BC Zone 8a Planting Calendar.pdf" in report["publications"]
    assert "reports/historical_review/CONTACT_SHEET.pdf" in report["publications"]


def test_visual_qa_fails_if_a_tracked_pdf_has_no_inventory_role(tmp_path, monkeypatch):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    visual_qa.write_report(tmp_path)
    monkeypatch.setattr(
        visual_qa,
        "_tracked_pdfs",
        lambda root: {filename for _, filename, _ in visual_qa.PUBLICATIONS} | {"new.pdf"},
    )

    result = visual_qa.validate_report(tmp_path)

    assert "Tracked PDF has no visual QA role: new.pdf" in result["errors"]


def test_repository_inventory_accounts_for_every_tracked_pdf():
    assert visual_qa._tracked_pdfs(ROOT) == TRACKED_PDF_PATHS


def test_visual_qa_inventory_detects_pdf_changes_after_snapshot(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    visual_qa.write_report(tmp_path)
    _write_pdf(tmp_path / visual_qa.PUBLICATIONS[0][1], page_count=2)

    result = visual_qa.validate_report(tmp_path)

    assert any("PDF hash differs" in error for error in result["errors"])
    assert any("page count differs" in error for error in result["errors"])


def test_visual_qa_requires_existing_pdf_and_rendered_preview(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    report = visual_qa.write_report(tmp_path)
    for publication in report["publications"].values():
        publication["pages"][0].update(
            rendered=True,
            render_scale_dpi=300,
            preview="preview.png",
            inspection="PASS",
            final_qa="APPROVED",
            resolution="NONE",
            reviewer="Reviewer",
            review_date="2026-01-15",
        )
    report_path = tmp_path / visual_qa.OUT_PATH
    report_path.write_text(json.dumps(report), encoding="utf-8")

    assert not visual_qa.validate_report(tmp_path)["summary"]["ready"]
    Image.new("RGB", (10, 10), "white").save(tmp_path / "preview.png")
    assert not visual_qa.validate_report(tmp_path)["summary"]["ready"]
    Image.new("RGB", (2550, 3300), "white").save(tmp_path / "preview.png")
    preview = tmp_path / "preview.png"
    with Image.open(preview) as image:
        width, height = image.size
    digest = hashlib.sha256(preview.read_bytes()).hexdigest()
    for publication in report["publications"].values():
        publication["pages"][0].update(
            preview_sha256=digest,
            preview_width_px=width,
            preview_height_px=height,
        )
    report_path.write_text(json.dumps(report), encoding="utf-8")
    assert visual_qa.validate_report(tmp_path)["summary"]["ready"]
    report["publications"][visual_qa.PUBLICATIONS[0][1]]["pages"][0].update(
        reviewer="", review_date=""
    )
    report_path.write_text(json.dumps(report), encoding="utf-8")
    unattributed = visual_qa.validate_report(tmp_path)
    assert unattributed["summary"]["pages_inspected"] == len(visual_qa.PUBLICATIONS) - 1
    assert any("missing reviewer identity" in error for error in unattributed["errors"])
    assert any("valid ISO review date" in error for error in unattributed["errors"])
    report["publications"][visual_qa.PUBLICATIONS[0][1]]["pages"][0].update(
        reviewer="Reviewer", review_date="2026-01-15"
    )
    report_path.write_text(json.dumps(report), encoding="utf-8")
    (tmp_path / visual_qa.PUBLICATIONS[0][1]).unlink()
    result = visual_qa.validate_report(tmp_path)
    assert any("publication PDF is missing" in error for error in result["errors"])
    assert not result["summary"]["ready"]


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
        preview="preview.png",
        inspection="PASS",
        final_qa="APPROVED",
        reviewer="Qualified reviewer",
        review_date="2026-01-15",
    )
    Image.new("RGB", (2550, 3300), "white").save(tmp_path / "preview.png")
    page["preview_sha256"] = hashlib.sha256((tmp_path / "preview.png").read_bytes()).hexdigest()
    page["preview_width_px"] = 2550
    page["preview_height_px"] = 3300
    report_path.write_text(json.dumps(report), encoding="utf-8")

    refreshed = visual_qa.write_report(tmp_path)
    assert refreshed["publications"][filename]["pages"][0]["reviewer"] == "Qualified reviewer"
    _write_pdf(tmp_path / filename, page_count=2)
    changed = visual_qa.write_report(tmp_path)

    assert changed["publications"][filename]["pages"][0]["final_qa"] == "NOT_VERIFIED"
    archived = next(
        snapshot for snapshot in changed["superseded_snapshots"] if snapshot["filename"] == filename
    )
    assert archived["pages_with_review_evidence"][0]["reviewer"] == "Qualified reviewer"


def test_visual_qa_migrates_matching_root_render_evidence_to_publication_folder(
    tmp_path, monkeypatch
):
    root_filename = "sample.pdf"
    moved_filename = "publications/components/sample.pdf"
    _write_pdf(tmp_path / root_filename)
    monkeypatch.setattr(visual_qa, "PUBLICATIONS", (("Sample PDF", root_filename, "component"),))
    report = visual_qa.write_report(tmp_path)
    page = report["publications"][root_filename]["pages"][0]
    preview = tmp_path / "preview.png"
    Image.new("RGB", (2550, 3300), "white").save(preview)
    page.update(
        rendered=True,
        render_scale_dpi=300,
        preview=preview.name,
        preview_sha256=hashlib.sha256(preview.read_bytes()).hexdigest(),
        preview_width_px=2550,
        preview_height_px=3300,
    )
    (tmp_path / visual_qa.OUT_PATH).write_text(json.dumps(report), encoding="utf-8")

    moved_path = tmp_path / moved_filename
    moved_path.parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / root_filename).rename(moved_path)
    monkeypatch.setattr(visual_qa, "PUBLICATIONS", (("Sample PDF", moved_filename, "component"),))

    migrated = visual_qa.write_report(tmp_path)

    migrated_page = migrated["publications"][moved_filename]["pages"][0]
    assert migrated_page["rendered"] is True
    assert migrated_page["preview_sha256"] == hashlib.sha256(preview.read_bytes()).hexdigest()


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


def test_visual_qa_renders_print_scale_but_does_not_mark_pages_inspected(tmp_path, monkeypatch):
    monkeypatch.setattr(
        visual_qa,
        "PUBLICATIONS",
        (("Synthetic PDF", "synthetic.pdf", "test fixture"),),
    )
    _write_pdf(tmp_path / "synthetic.pdf")

    with pytest.raises(ValueError, match="at least 300 DPI"):
        visual_qa.render_pages(tmp_path, dpi=144)
    result = visual_qa.render_pages(tmp_path, dpi=300)
    report = json.loads((tmp_path / visual_qa.OUT_PATH).read_text(encoding="utf-8"))
    page = report["publications"]["synthetic.pdf"]["pages"][0]
    preview = tmp_path / page["preview"]

    assert result == {"publications": 1, "pages_rendered": 1, "dpi": 300}
    assert page["rendered"] is True
    assert page["render_scale_dpi"] == 300
    assert len(page["preview_sha256"]) == 64
    assert page["preview_width_px"] >= 2550
    assert page["preview_height_px"] >= 3300
    assert page["inspection"] == "NOT_INSPECTED"
    assert page["final_qa"] == "NOT_VERIFIED"
    with Image.open(preview) as image:
        assert image.width >= 2550 and image.height >= 3300
    audit = visual_qa.validate_report(tmp_path)
    assert audit["summary"]["pages_rendered"] == 1
    assert audit["summary"]["pages_inspected"] == 0
    assert audit["summary"]["ready"] is False
    before = preview.read_bytes()
    rerun = visual_qa.render_pages(tmp_path, dpi=300)
    assert rerun["pages_rendered"] == 0
    assert preview.read_bytes() == before


def test_visual_qa_does_not_replace_invalid_reviewed_preview(tmp_path, monkeypatch):
    monkeypatch.setattr(
        visual_qa, "PUBLICATIONS", (("Synthetic PDF", "synthetic.pdf", "test fixture"),)
    )
    _write_pdf(tmp_path / "synthetic.pdf")
    visual_qa.render_pages(tmp_path)
    report_path = tmp_path / visual_qa.OUT_PATH
    report = json.loads(report_path.read_text(encoding="utf-8"))
    page = report["publications"]["synthetic.pdf"]["pages"][0]
    page.update(inspection="PASS", reviewer="Reviewer", review_date="2026-01-15")
    report_path.write_text(json.dumps(report), encoding="utf-8")
    preview = tmp_path / page["preview"]
    preview.write_bytes(b"damaged")

    with pytest.raises(ValueError, match="cannot replace a reviewed preview"):
        visual_qa.render_pages(tmp_path)
    assert preview.read_bytes() == b"damaged"
    refreshed = json.loads(report_path.read_text(encoding="utf-8"))
    assert refreshed["publications"]["synthetic.pdf"]["pages"][0]["reviewer"] == "Reviewer"


def test_visual_qa_rejects_stale_render_flags_and_clears_them_on_refresh(tmp_path):
    for _, filename, _ in visual_qa.PUBLICATIONS:
        _write_pdf(tmp_path / filename)
    report = visual_qa.write_report(tmp_path)
    filename = visual_qa.PUBLICATIONS[0][1]
    page = report["publications"][filename]["pages"][0]
    page.update(rendered=True, render_scale_dpi=300, preview="missing.jpg")
    report_path = tmp_path / visual_qa.OUT_PATH
    report_path.write_text(json.dumps(report), encoding="utf-8")

    result = visual_qa.validate_report(tmp_path)
    assert result["summary"]["pages_rendered"] == 0
    assert any("invalid rendered-preview evidence" in error for error in result["errors"])

    refreshed = visual_qa.write_report(tmp_path)
    page = refreshed["publications"][filename]["pages"][0]
    assert page["rendered"] is False
    assert page["preview"] is None
    assert refreshed["invalidated_render_evidence"][0]["page"] == 1
