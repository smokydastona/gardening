from pathlib import Path

import pytest
from pypdf import PdfReader
from pypdf.generic import NameObject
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
    assert len(reader.pages) == 3 + (2 * len(COMPONENT_PDFS))
    assert validate_complete_reader_pdf(tmp_path, reader)["pdf_pages"] == len(reader.pages)

    text = [page.extract_text() or "" for page in reader.pages]
    for index, (title, _) in enumerate(COMPONENT_PDFS):
        component_start = 3 + index * 2
        assert title in text[1]
        assert f"{title}: opening page" in text[component_start]
        assert f"{title}: continued content" in text[component_start + 1]

    links = [
        annotation.get_object()
        for annotation in reader.pages[1].get("/Annots", [])
    ]
    assert len(links) == len(COMPONENT_PDFS) + 1
    assert all(link["/Subtype"] == "/Link" for link in links)
    assert READER_EDITION_TITLE in " ".join(text[0].split()) and "Contents" not in text[0]
    assert "Quick reference" in text[1]
    quick_links = [annotation.get_object() for annotation in reader.pages[2].get("/Annots", [])]
    assert [reader.get_page_number(link["/A"]["/D"][0]) for link in quick_links] == [
        5, 7, 9, 11, 3,
    ]
    first_destination = quick_links[0]["/A"]["/D"]
    quick_links[0]["/A"][NameObject("/D")] = quick_links[1]["/A"]["/D"]
    quick_links[1]["/A"][NameObject("/D")] = first_destination
    with pytest.raises(ValueError, match="corresponding volumes"):
        validate_complete_reader_pdf(tmp_path, reader)


def test_committed_handbook_matches_committed_components() -> None:
    """The primary deliverable retains every page of the current components."""
    from gardening.publishing.combined_pdf import BASE_DIR

    handbook = PdfReader(str(BASE_DIR / PRIMARY_DELIVERABLE_PDF), strict=True)
    pages = iter(handbook.pages[3:])
    for title, filename in COMPONENT_PDFS:
        component = PdfReader(str(BASE_DIR / filename), strict=True)
        for number, expected in enumerate(component.pages, start=1):
            actual = next(pages, None)
            assert actual is not None, f"Handbook is shorter than its components ({title} p{number})"
            assert (actual.extract_text() or "") == (expected.extract_text() or ""), (
                f"Handbook is stale: {title} page {number} differs. Run 'gardening build all' and commit the PDFs."
            )
    assert next(pages, None) is None, "Handbook has pages beyond its components"
