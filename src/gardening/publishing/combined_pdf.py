"""Assemble the five publication components into one navigable reader edition."""

from __future__ import annotations

from io import BytesIO
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

from gardening.publishing.design import BOOK_PAGE_SIZE

BASE_DIR = Path(__file__).resolve().parents[3]
READER_NOTE_FONT = "ReenieBeanie"

COMPONENT_PDFS = (
    (
        "Errington Gardening Encyclopedia",
        "publications/components/Errington_Gardening_Encyclopedia.pdf",
    ),
    ("Monthly Gardening Guide", "publications/components/Errington_Monthly_Gardening_Guide.pdf"),
    (
        "Illustrated Plant Directory",
        "publications/components/Errington_Illustrated_Plant_Directory.pdf",
    ),
    (
        "Botanical Illustration Collection",
        "publications/components/Errington_Botanical_Illustration_Collection.pdf",
    ),
    (
        "Educational Figure Collection",
        "publications/components/Errington_Educational_Figure_Collection.pdf",
    ),
)
PRIMARY_DELIVERABLE_PDF = "Errington_Complete_Gardening_Handbook.pdf"
READER_EDITION_TITLE = "Errington Gardening Encyclopedia"
AUTHOR = "Errington Gardening Encyclopedia Editorial Project"


def _build_contents_page(
    section_rows: list[tuple[str, int, int]],
) -> tuple[PdfReader, list[tuple[float, float, int]]]:
    if READER_NOTE_FONT not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(
            TTFont(READER_NOTE_FONT, str(BASE_DIR / "fonts" / "ReenieBeanie.ttf"))
        )
    buffer = BytesIO()
    page_width, page_height = BOOK_PAGE_SIZE
    pdf = canvas.Canvas(buffer, pagesize=BOOK_PAGE_SIZE, pageCompression=1)
    links: list[tuple[float, float, int]] = []
    pdf.setTitle(READER_EDITION_TITLE)
    pdf.setAuthor(AUTHOR)
    pdf.setSubject("Complete reader edition assembled from five validated publication components")

    pdf.setFillColor(colors.HexColor("#f4efe2"))
    pdf.rect(0, 0, page_width, page_height, stroke=0, fill=1)
    pdf.setStrokeColor(colors.HexColor("#a58a65"))
    pdf.setLineWidth(1.2)
    pdf.rect(24, 24, page_width - 48, page_height - 48, stroke=1, fill=0)
    pdf.setLineWidth(0.35)
    pdf.rect(29, 29, page_width - 58, page_height - 58, stroke=1, fill=0)

    pdf.setFillColor(colors.HexColor("#344b36"))
    pdf.setFont("Times-Bold", 19)
    pdf.drawString(45, page_height - 72, READER_EDITION_TITLE)
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont("Times-Roman", 10.5)
    pdf.drawString(
        45,
        page_height - 98,
        "A gardening handbook organized as a navigable encyclopedia of five volumes",
    )

    pdf.setFont("Times-Bold", 16)
    pdf.drawString(45, page_height - 150, "Contents")
    pdf.setStrokeColor(colors.HexColor("#9c9c92"))
    pdf.line(45, page_height - 158, page_width - 45, page_height - 158)

    pdf.setFillColor(colors.HexColor("#31557b"))
    pdf.setFont("Times-Italic", 9)
    pdf.drawString(50, page_height - 184, "Quick reference — page 3")
    links.append((40, page_height - 189, 2))
    y = page_height - 216
    for title, start_page, end_page in section_rows:
        pdf.setFillColor(colors.HexColor("#222222"))
        pdf.setFont("Times-Roman", 12)
        pdf.drawString(50, y, title)
        page_label = str(start_page) if start_page == end_page else f"{start_page}–{end_page}"
        pdf.drawRightString(page_width - 50, y, page_label)
        links.append((40, y - 5, start_page - 1))
        y -= 30

    pdf.setFillColor(colors.HexColor("#31557b"))
    pdf.setFont(READER_NOTE_FONT, 14)
    pdf.drawString(45, 91, "Note: Use the bookmarks to jump between volumes.")
    pdf.setFillColor(colors.HexColor("#555555"))
    pdf.setFont("Times-Italic", 9)
    pdf.drawString(45, 112, "Page ranges are PDF pages; printed folios restart in each volume.")
    pdf.drawString(45, 70, "Handwritten-style additions are editorial design,")
    pdf.drawString(45, 59, "not historical annotations or evidence.")
    pdf.save()
    buffer.seek(0)
    return PdfReader(buffer, strict=True), links


def _build_quick_reference_page() -> tuple[PdfReader, list[tuple[float, float, int]]]:
    buffer = BytesIO()
    width, height = BOOK_PAGE_SIZE
    pdf = canvas.Canvas(buffer, pagesize=BOOK_PAGE_SIZE, pageCompression=1)
    pdf.setFillColor(colors.HexColor("#f4efe2"))
    pdf.rect(0, 0, width, height, stroke=0, fill=1)
    pdf.setStrokeColor(colors.HexColor("#a58a65"))
    pdf.rect(24, 24, width - 48, height - 48, stroke=1, fill=0)
    pdf.setFillColor(colors.HexColor("#344b36"))
    pdf.setFont("Times-Bold", 17)
    pdf.drawString(45, height - 70, "Quick reference — find it fast")
    pdf.setFillColor(colors.HexColor("#333333"))
    pdf.setFont("Times-Roman", 9.5)
    pdf.drawString(
        45,
        height - 88,
        "Navigation to existing material; this page adds no new gardening recommendations.",
    )

    items = (
        (
            "Find a month’s source entries",
            "Volume II — Monthly Gardening Calendar",
            "The source rows and editorial action labels are not independently verified recommendations.",
        ),
        (
            "Look up a plant by common or recorded scientific name",
            "Volume III — Illustrated Plant Directory",
            "The index preserves recorded names and their verification state.",
        ),
        (
            "Check botanical illustration review status",
            "Volume IV — Botanical Illustration Atlas",
            "Unapproved artwork is withheld from the publication.",
        ),
        (
            "Browse educational figure concepts",
            "Volume V — Educational Figures and Diagrams",
            "Captions and concepts do not imply that diagrams are complete or approved.",
        ),
        (
            "Climate qualification",
            "Volume I — Errington Gardening Encyclopedia",
            "Canadian Zone 8a is a provisional regional planning baseline. Frost anchors are approximate, not guarantees.",
        ),
    )
    page_starts: list[int] = []
    y = height - 130
    for heading, target, detail in items:
        pdf.setFillColor(colors.HexColor("#51664e"))
        pdf.setFont("Times-Bold", 11)
        pdf.drawString(48, y, heading)
        y -= 15
        pdf.setFillColor(colors.HexColor("#31557b"))
        pdf.setFont("Times-Roman", 9.5)
        pdf.drawString(58, y, target)
        page_starts.append(round(y))
        y -= 13
        pdf.setFillColor(colors.HexColor("#333333"))
        pdf.setFont("Times-Roman", 8.5)
        detail_lines = simpleSplit(detail, "Times-Roman", 8.5, width - 104)
        for line in detail_lines:
            pdf.drawString(58, y, line)
            y -= 11
        y -= 13
    pdf.setFillColor(colors.HexColor("#7b756c"))
    pdf.setFont("Times-Italic", 8)
    pdf.drawString(45, 50, "Use the bookmarks and volume links to continue to the source records.")
    pdf.save()
    buffer.seek(0)
    return PdfReader(buffer, strict=True), [
        (48, y - 1, index) for y, index in zip(page_starts, (1, 2, 3, 4, 0))
    ]


def build_combined_pdf(base_dir: Path) -> Path:
    components: list[tuple[str, Path, int]] = []
    for title, filename in COMPONENT_PDFS:
        path = base_dir / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required publication component is missing: {filename}")
        reader = PdfReader(str(path), strict=True)
        if not reader.pages:
            raise ValueError(f"Publication component has no pages: {filename}")
        components.append((title, path, len(reader.pages)))

    if components[0][2] < 2:
        raise ValueError("The encyclopedia component must contain a cover and content pages.")

    page_cursor = 4
    contents_rows = []
    for index, (title, _, page_count) in enumerate(components):
        included_page_count = page_count - 1 if index == 0 else page_count
        contents_rows.append((title, page_cursor, page_cursor + included_page_count - 1))
        page_cursor += included_page_count

    contents_reader, link_rows = _build_contents_page(contents_rows)
    quick_reader, quick_links = _build_quick_reference_page()
    writer = PdfWriter()
    writer.append(components[0][1], pages=(0, 1), import_outline=False)
    writer.append(contents_reader, import_outline=False)
    writer.append(quick_reader, import_outline=False)
    for index, (title, path, page_count) in enumerate(components):
        if index == 0:
            writer.append(
                path,
                pages=(1, page_count),
                outline_item=title,
                import_outline=True,
            )
        else:
            writer.append(path, outline_item=title, import_outline=True)

    for x1, y1, page_index in link_rows:
        y2 = y1 + 20
        writer.add_annotation(
            1,
            {
                "/Type": "/Annot",
                "/Subtype": "/Link",
                "/Rect": [x1, y1, BOOK_PAGE_SIZE[0] - 40, y2],
                "/Border": [0, 0, 0],
                "/A": {
                    "/S": "/GoTo",
                    "/D": [
                        writer.pages[page_index].indirect_reference,
                        "/Fit",
                    ],
                },
            },
        )
    component_start_indexes = []
    cursor = 3
    for index, (_, _, page_count) in enumerate(components):
        component_start_indexes.append(cursor)
        cursor += page_count - 1 if index == 0 else page_count
    for x1, y1, component_index in quick_links:
        target_page = component_start_indexes[component_index]
        writer.add_annotation(
            2,
            {
                "/Type": "/Annot",
                "/Subtype": "/Link",
                "/Rect": [x1, y1, BOOK_PAGE_SIZE[0] - 40, y1 + 16],
                "/Border": [0, 0, 0],
                "/A": {
                    "/S": "/GoTo",
                    "/D": [writer.pages[target_page].indirect_reference, "/Fit"],
                },
            },
        )

    writer.add_metadata(
        {
            "/Title": READER_EDITION_TITLE,
            "/Author": AUTHOR,
            "/Subject": "Complete edition combining five validated publication components",
        }
    )
    output = base_dir / PRIMARY_DELIVERABLE_PDF
    with output.open("wb") as handle:
        writer.write(handle)
    return output
