import json
import hashlib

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
