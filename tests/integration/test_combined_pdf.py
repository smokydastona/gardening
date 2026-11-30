from pathlib import Path

import pytest
from PIL import Image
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


def _write_component(path: Path, label: str, cover_image: Path | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pdf = canvas.Canvas(str(path), pagesize=(612, 792))
    pdf.setTitle(label)
    pdf.setAuthor("Test Publisher")
    for page_index, page in enumerate(("opening page", "continued content")):
        pdf.drawString(72, 720, f"{label}: {page}")
        if page_index == 0 and cover_image:
            pdf.drawImage(str(cover_image), 72, 500, width=100, height=150)
        pdf.showPage()
    pdf.save()


def test_combined_reader_preserves_all_sections_and_navigation(tmp_path: Path) -> None:
    cover_image = tmp_path / "cover.png"
    Image.new("RGB", (20, 30), "#51664e").save(cover_image)
    for index, (title, filename) in enumerate(COMPONENT_PDFS):
        _write_component(tmp_path / filename, title, cover_image if index == 0 else None)

    output = build_combined_pdf(tmp_path)
    reader = PdfReader(str(output), strict=True)

    assert output.name == PRIMARY_DELIVERABLE_PDF
    assert reader.metadata["/Title"] == READER_EDITION_TITLE
    assert len(reader.pages) == 2 + (2 * len(COMPONENT_PDFS))
    assert len(reader.pages[0].images) == 1
    assert validate_complete_reader_pdf(tmp_path, reader)["pdf_pages"] == len(reader.pages)

    text = [page.extract_text() or "" for page in reader.pages]
    assert "Errington Gardening Encyclopedia: opening page" in text[0]
    assert "Errington Gardening Encyclopedia: continued content" in text[3]
    for index, (title, _) in enumerate(COMPONENT_PDFS[1:], start=1):
        component_start = 4 + (index - 1) * 2
        assert title in text[1]
        assert f"{title}: opening page" in text[component_start]
        assert f"{title}: continued content" in text[component_start + 1]

    links = [annotation.get_object() for annotation in reader.pages[1].get("/Annots", [])]
    assert len(links) == len(COMPONENT_PDFS) + 1
    assert all(link["/Subtype"] == "/Link" for link in links)
    assert "Contents" not in text[0]
    assert "Quick reference" in text[1]
    assert READER_EDITION_TITLE in text[1]
    assert "gardening handbook" in text[1].casefold()
    quick_links = [annotation.get_object() for annotation in reader.pages[2].get("/Annots", [])]
    assert [reader.get_page_number(link["/A"]["/D"][0]) for link in quick_links] == [
        4,
        6,
        8,
        10,
        3,
    ]
    first_destination = quick_links[0]["/A"]["/D"]
    quick_links[0]["/A"][NameObject("/D")] = quick_links[1]["/A"]["/D"]
    quick_links[1]["/A"][NameObject("/D")] = first_destination
    with pytest.raises(ValueError, match="corresponding volumes"):
        validate_complete_reader_pdf(tmp_path, reader)


def test_committed_handbook_matches_committed_components() -> None:
    """The handbook leads with the volume cover and retains all interior pages."""
    from gardening.publishing.combined_pdf import BASE_DIR

    handbook = PdfReader(str(BASE_DIR / PRIMARY_DELIVERABLE_PDF), strict=True)
    first_component = PdfReader(str(BASE_DIR / COMPONENT_PDFS[0][1]), strict=True)
    assert {image.data for image in handbook.pages[0].images} & {
        image.data for image in first_component.pages[0].images
    }
    pages = iter(handbook.pages[3:])
    for index, (title, filename) in enumerate(COMPONENT_PDFS):
        component = PdfReader(str(BASE_DIR / filename), strict=True)
        expected_pages = component.pages[1:] if index == 0 else component.pages
        for number, expected in enumerate(expected_pages, start=2 if index == 0 else 1):
            actual = next(pages, None)
            assert actual is not None, (
                f"Handbook is shorter than its components ({title} p{number})"
            )
            assert (actual.extract_text() or "") == (expected.extract_text() or ""), (
                f"Handbook is stale: {title} page {number} differs. Run 'gardening build all' and commit the PDFs."
            )
    assert next(pages, None) is None, "Handbook has pages beyond its components"


def test_short_climate_list_stays_with_its_lead_in() -> None:
    """Keep short lists from splitting immediately after their introductory sentence."""
    from gardening.publishing.combined_pdf import BASE_DIR

    encyclopedia = PdfReader(str(BASE_DIR / COMPONENT_PDFS[0][1]), strict=True)
    pages = [" ".join((page.extract_text() or "").split()) for page in encyclopedia.pages]
    relevant = [page for page in pages if "supports a mixed seasonal strategy:" in page]

    assert len(relevant) == 1
    assert all(
        phrase in relevant[0]
        for phrase in (
            "Some plants are started indoors before outdoor conditions are stable.",
            "Some are direct sown once conditions allow.",
            "Ornamentals are also managed through bloom and divide cycles",
        )
    )


def test_directory_letter_heading_stays_with_its_first_profile() -> None:
    from gardening.publishing.combined_pdf import BASE_DIR

    directory = PdfReader(str(BASE_DIR / COMPONENT_PDFS[2][1]), strict=True)
    pages = [" ".join((page.extract_text() or "").split()) for page in directory.pages]

    assert any("C Cabbage" in page for page in pages)
