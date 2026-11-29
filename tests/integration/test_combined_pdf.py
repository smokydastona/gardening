from pathlib import Path

from pypdf import PdfReader
from reportlab.pdfgen import canvas

from gardening.publishing.combined_pdf import (
    COMPONENT_PDFS,
    PRIMARY_DELIVERABLE_PDF,
    READER_EDITION_TITLE,
    build_combined_pdf,
)
from gardening.validation.pipeline import validate_complete_reader_pdf


def _write_component(path: Path, label: str) -> None:
    pdf = canvas.Canvas(str(path), pagesize=(612, 792))
    pdf.setTitle(label)
    pdf.setAuthor("Test Publisher")
    for page in ("opening page", "continued content"):
        pdf.drawString(72, 720, f"{label}: {page}")
        pdf.showPage()
    pdf.save()


def test_combined_reader_preserves_all_sections_and_navigation(tmp_path: Path) -> None:
    for title, filename in COMPONENT_PDFS:
        _write_component(tmp_path / filename, title)

    output = build_combined_pdf(tmp_path)
    reader = PdfReader(str(output), strict=True)

    assert output.name == PRIMARY_DELIVERABLE_PDF
    assert reader.metadata["/Title"] == READER_EDITION_TITLE
    assert len(reader.pages) == 2 + (2 * len(COMPONENT_PDFS))
    assert validate_complete_reader_pdf(tmp_path, reader)["pdf_pages"] == len(reader.pages)

    text = [page.extract_text() or "" for page in reader.pages]
    for index, (title, _) in enumerate(COMPONENT_PDFS):
        component_start = 2 + index * 2
        assert title in text[0]
        assert f"{title}: opening page" in text[component_start]
        assert f"{title}: continued content" in text[component_start + 1]

    links = [
        annotation.get_object()
        for annotation in reader.pages[0].get("/Annots", [])
    ]
    assert len(links) == len(COMPONENT_PDFS) + 1
    assert all(link["/Subtype"] == "/Link" for link in links)
    assert "Quick reference" in text[0]
    assert len(reader.pages[1].get("/Annots", [])) == len(COMPONENT_PDFS)


def test_committed_handbook_matches_committed_components() -> None:
    """The primary deliverable must contain exactly the current component PDFs after its contents page."""
    from gardening.publishing.combined_pdf import BASE_DIR

    handbook = PdfReader(str(BASE_DIR / PRIMARY_DELIVERABLE_PDF), strict=True)
    pages = iter(handbook.pages[2:])
    for title, filename in COMPONENT_PDFS:
        component = PdfReader(str(BASE_DIR / filename), strict=True)
        for number, expected in enumerate(component.pages, start=1):
            actual = next(pages, None)
            assert actual is not None, f"Handbook is shorter than its components ({title} p{number})"
            assert (actual.extract_text() or "") == (expected.extract_text() or ""), (
                f"Handbook is stale: {title} page {number} differs. Run 'gardening build all' and commit the PDFs."
            )
    assert next(pages, None) is None, "Handbook has pages beyond its components"
