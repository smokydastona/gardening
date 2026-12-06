import hashlib
import json

from PIL import Image
from pypdf import PdfWriter

from gardening.reporting import repository_inventory


def test_repository_inventory_is_hash_bound_and_generates_current_baseline(tmp_path, monkeypatch):
    source = tmp_path / "plant_registry.csv"
    source.write_text("plant_id,display_name\nplant-test,Test plant\n", encoding="utf-8")
    calendar = tmp_path / "errington_calendar_entries.csv"
    calendar.write_text("month,plant_text\nJANUARY,Test plant\n", encoding="utf-8")
    pdf = tmp_path / "sample.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    with pdf.open("wb") as stream:
        writer.write(stream)

    monkeypatch.setattr(
        repository_inventory.visual_qa,
        "PUBLICATIONS",
        (("Sample PDF", "sample.pdf", "test fixture"),),
    )

    first = repository_inventory.write_inventory(tmp_path)
    second = repository_inventory.write_inventory(tmp_path)

    assert first["inventory_id"] == second["inventory_id"]
    assert first["counts"]["plants"] == 1
    assert first["counts"]["calendar_entries"] == 1
    assert first["counts"]["pdf_files"] == 1
    assert first["counts"]["pdf_pages"] == 1
    assert first["counts"]["pages_rendered_with_valid_preview"] == 0
    saved = json.loads((tmp_path / repository_inventory.INVENTORY_PATH).read_text())
    assert saved["inventory_id"] == first["inventory_id"]
    baseline = (tmp_path / repository_inventory.CURRENT_BASELINE_PATH).read_text()
    assert "1 PDFs; 1 pages total; 0 pages have a current" in baseline
    qa_report = (tmp_path / repository_inventory.PUBLICATION_QA_PATH).read_text()
    assert f"Inventory ID: `{first['inventory_id']}`" in qa_report
    assert "plant_registry.csv` — SHA-256" in qa_report
    assert "| PDF | Role | Pages | SHA-256 |" in qa_report
    status = (tmp_path / repository_inventory.PROJECT_STATUS_PATH).read_text()
    assert "Latest successful build:** NOT VERIFIED" in status
    assert "edition version `0.2.0`" in status
    assert "Human-inspected publication pages | 0 / 1 | PENDING" in status
    register = json.loads((tmp_path / repository_inventory.PUBLICATION_REGISTER_PATH).read_text())
    sample = register["publications"][0]
    assert sample["filename"] == "sample.pdf"
    assert sample["publication_approval_status"] == "NOT_APPROVED"
    assert sample["human_inspection_status"] == "NOT_VERIFIED"
    assert sample["page_count"] == 1


def test_repository_inventory_binds_render_and_inspection_to_current_pdf(tmp_path, monkeypatch):
    pdf = tmp_path / "sample.pdf"
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    with pdf.open("wb") as stream:
        writer.write(stream)
    preview = tmp_path / "preview.png"
    Image.new("RGB", (300, 300), "white").save(preview)
    preview_hash = hashlib.sha256(preview.read_bytes()).hexdigest()
    pdf_hash = hashlib.sha256(pdf.read_bytes()).hexdigest()
    report_path = tmp_path / repository_inventory.visual_qa.OUT_PATH
    report_path.parent.mkdir(parents=True)
    report = {
        "publications": {
            "sample.pdf": {
                "sha256": "stale-pdf-hash",
                "page_count": 1,
                "pages": [
                    {
                        "page": 1,
                        "rendered": True,
                        "render_scale_dpi": 300,
                        "preview": "preview.png",
                        "preview_sha256": preview_hash,
                        "preview_width_px": 300,
                        "preview_height_px": 300,
                        "media_box": {"width_points": 72, "height_points": 72},
                        "inspection": "PASS",
                        "final_qa": "APPROVED",
                        "resolution": "NONE",
                        "reviewer": "reviewer",
                        "review_date": "2026-11-30",
                    }
                ],
            }
        }
    }
    report_path.write_text(json.dumps(report), encoding="utf-8")
    monkeypatch.setattr(
        repository_inventory.visual_qa,
        "PUBLICATIONS",
        (("Sample PDF", "sample.pdf", "test fixture"),),
    )

    stale = repository_inventory.build_inventory(tmp_path)
    assert stale["counts"]["pages_rendered_with_valid_preview"] == 0
    assert stale["counts"]["pages_visually_inspected_with_valid_preview"] == 0
    assert stale["counts"]["pages_approved_with_valid_preview"] == 0

    report["publications"]["sample.pdf"]["sha256"] = pdf_hash
    report_path.write_text(json.dumps(report), encoding="utf-8")
    current = repository_inventory.build_inventory(tmp_path)
    assert current["counts"]["pages_rendered_with_valid_preview"] == 1
    assert current["counts"]["pages_visually_inspected_with_valid_preview"] == 1
    assert current["counts"]["pages_approved_with_valid_preview"] == 1
    assert stale["inventory_id"] != current["inventory_id"]
    report["publications"]["sample.pdf"]["pages"][0]["reviewer"] = ""
    report_path.write_text(json.dumps(report), encoding="utf-8")
    unattributed = repository_inventory.build_inventory(tmp_path)
    assert unattributed["counts"]["pages_visually_inspected_with_valid_preview"] == 0
    assert unattributed["counts"]["pages_approved_with_valid_preview"] == 0


def test_ai_page_screening_is_hash_bound_and_never_counts_as_human_approval(tmp_path, monkeypatch):
    pdf = tmp_path / "publications" / "sample.pdf"
    pdf.parent.mkdir()
    writer = PdfWriter()
    writer.add_blank_page(width=72, height=72)
    with pdf.open("wb") as stream:
        writer.write(stream)
    preview = tmp_path / "preview.png"
    Image.new("RGB", (300, 300), "white").save(preview)
    preview_hash = hashlib.sha256(preview.read_bytes()).hexdigest()
    pdf_hash = hashlib.sha256(pdf.read_bytes()).hexdigest()
    report_path = tmp_path / repository_inventory.visual_qa.OUT_PATH
    report_path.parent.mkdir(parents=True)
    report_path.write_text(
        json.dumps(
            {
                "publications": {
                    "publications/sample.pdf": {
                        "sha256": pdf_hash,
                        "page_count": 1,
                        "pages": [
                            {
                                "page": 1,
                                "rendered": True,
                                "render_scale_dpi": 300,
                                "preview": "preview.png",
                                "preview_sha256": preview_hash,
                                "preview_width_px": 300,
                                "preview_height_px": 300,
                                "media_box": {"width_points": 72, "height_points": 72},
                                "inspection": "NOT_INSPECTED",
                                "final_qa": "NOT_VERIFIED",
                                "resolution": "OPEN",
                                "reviewer": "",
                                "review_date": "",
                            }
                        ],
                    }
                }
            }
        ),
        encoding="utf-8",
    )
    ai_report = tmp_path / "reports/AI_PAGE_VISUAL_INSPECTION.csv"
    ai_report.parent.mkdir(parents=True, exist_ok=True)
    row = (
        "pdf_filename,pdf_sha256,page_number,preview_filename,preview_sha256,"
        "reviewer,inspection_date,inspection_status,publication_approval\n"
        f"sample.pdf,{pdf_hash},1,preview.png,{preview_hash},GitHub Copilot (AI),"
        "2026-11-30T14:00:00+00:00,PASS_NO_OBVIOUS_ANOMALIES,NOT_APPROVED\n"
    )
    ai_report.write_text(row, encoding="utf-8")
    monkeypatch.setattr(
        repository_inventory.visual_qa,
        "PUBLICATIONS",
        (("Sample PDF", "publications/sample.pdf", "test fixture"),),
    )

    screened = repository_inventory.build_inventory(tmp_path)
    assert screened["counts"]["pages_ai_screened_with_valid_preview"] == 1
    assert screened["counts"]["pages_ai_flagged_with_valid_preview"] == 0
    assert screened["counts"]["pages_visually_inspected_with_valid_preview"] == 0
    assert screened["counts"]["pages_approved_with_valid_preview"] == 0

    ai_report.write_text(row + row.splitlines(keepends=True)[1].replace(
        "sample.pdf,", "publications/sample.pdf,", 1
    ), encoding="utf-8")
    assert repository_inventory.build_inventory(tmp_path)["counts"][
        "pages_ai_screened_with_valid_preview"
    ] == 0

    ai_report.write_text(row, encoding="utf-8")
    other = tmp_path / "other" / "sample.pdf"
    other.parent.mkdir()
    other.write_bytes(pdf.read_bytes())
    monkeypatch.setattr(
        repository_inventory.visual_qa,
        "PUBLICATIONS",
        (("Sample PDF", "publications/sample.pdf", "test fixture"),
         ("Other PDF", "other/sample.pdf", "test fixture")),
    )
    assert repository_inventory.build_inventory(tmp_path)["counts"][
        "pages_ai_screened_with_valid_preview"
    ] == 0
    monkeypatch.setattr(
        repository_inventory.visual_qa,
        "PUBLICATIONS",
        (("Sample PDF", "publications/sample.pdf", "test fixture"),),
    )

    ai_report.write_text(
        row.replace("PASS_NO_OBVIOUS_ANOMALIES", "FAIL_NEEDS_VISUAL_REVIEW"),
        encoding="utf-8",
    )
    flagged = repository_inventory.build_inventory(tmp_path)
    assert flagged["counts"]["pages_ai_screened_with_valid_preview"] == 1
    assert flagged["counts"]["pages_ai_flagged_with_valid_preview"] == 1
    assert flagged["counts"]["pages_visually_inspected_with_valid_preview"] == 0
    assert flagged["counts"]["pages_approved_with_valid_preview"] == 0

    ai_report.write_text(row, encoding="utf-8")
    original_preview = preview.read_bytes()
    Image.new("RGB", (300, 300), "black").save(preview)
    assert repository_inventory.build_inventory(tmp_path)["counts"][
        "pages_ai_screened_with_valid_preview"
    ] == 0
    preview.write_bytes(original_preview)

    ai_report.write_text(row.replace(pdf_hash, "0" * 64), encoding="utf-8")
    stale = repository_inventory.build_inventory(tmp_path)
    assert stale["counts"]["pages_ai_screened_with_valid_preview"] == 0
    assert stale["counts"]["pages_ai_flagged_with_valid_preview"] == 0


def test_calendar_inventory_uses_review_register_dimensions(tmp_path, monkeypatch):
    review_path = tmp_path / "reports/calendar_audit/CALENDAR_REVIEW_REGISTER.csv"
    review_path.parent.mkdir(parents=True)
    review_path.write_text(
        "decision,reviewer_status,publication_status,plant_identity_status\n"
        "UNRESOLVED,PENDING,WITHHELD_UNVERIFIED,GROUPED_UNRESOLVED\n",
        encoding="utf-8",
    )
    monkeypatch.setattr(
        repository_inventory.calendar_audit,
        "validate_review_register",
        lambda _root: {
            "errors": [],
            "summary": {
                "verified": 0,
                "corrected": 0,
                "rejected": 0,
                "unresolved": 1,
                "approved_for_publication": 0,
            },
        },
    )

    inventory = repository_inventory.build_inventory(tmp_path)

    assert inventory["counts"]["calendar_entries_unresolved"] == 1
    assert inventory["counts"]["calendar_entries_reviewed"] == 0
    assert inventory["counts"]["calendar_entries_approved_for_publication"] == 0
    assert inventory["status_counts"]["calendar_review_decisions"] == {"UNRESOLVED": 1}
    assert inventory["status_counts"]["calendar_reviewer_status"] == {"PENDING": 1}
    assert inventory["status_counts"]["calendar_publication_status"] == {"WITHHELD_UNVERIFIED": 1}
    report = repository_inventory.render_publication_qa_report(inventory)
    assert "1 unresolved" in report
    assert '"UNRESOLVED": 1' in report
