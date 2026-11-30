"""Shared publication design tokens and page chrome for all five volumes.

Every volume uses one portrait book page so the combined edition has a single geometry. Landscape is not used.
"""

from __future__ import annotations

import re

from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import simpleSplit

SERIES_TITLE = "Errington Gardening Encyclopedia"
BOOK_PAGE_SIZE = (6.125 * inch, 9.25 * inch)
MARGIN_X = 0.62 * inch
MARGIN_TOP = 0.72 * inch
MARGIN_BOTTOM = 0.72 * inch
TEXT_WIDTH = BOOK_PAGE_SIZE[0] - 2 * MARGIN_X

PAPER_COLOR = colors.HexColor("#f6f0e2")
INK_COLOR = colors.HexColor("#2d2a26")
ACCENT_COLOR = colors.HexColor("#51664e")
MUTED_COLOR = colors.HexColor("#7b756c")
RULE_COLOR = colors.HexColor("#cbb99b")
GRID_COLOR = colors.HexColor("#b9ad96")

CHAPTER_COLORS = {
    "climate": colors.HexColor("#46647b"),
    "soil": colors.HexColor("#896a48"),
    "vegetable": colors.HexColor("#4f6b46"),
    "flower": colors.HexColor("#806080"),
    "fruit": colors.HexColor("#9a4f4d"),
    "native": colors.HexColor("#5f7257"),
    "pollinator": colors.HexColor("#a9782c"),
}

MONTH_COLORS = tuple(
    colors.HexColor(value)
    for value in (
        "#607887",
        "#758a88",
        "#73866a",
        "#7c8e66",
        "#68834f",
        "#80904e",
        "#9b8545",
        "#a36f45",
        "#a35e49",
        "#8b5a4b",
        "#695f5a",
        "#4e6574",
    )
)

BODY_FONT = "Times-Roman"
BODY_BOLD_FONT = "Times-Bold"
BODY_ITALIC_FONT = "Times-Italic"
DISPLAY_FONT = "ReenieBeanie"

# Minimum sizes (pt) enforced by tests for the volumes that use these tokens.
BODY_SIZE = 10.5
TABLE_SIZE = 9.0
CAPTION_SIZE = 9.0
MIN_TEXT_SIZE = 9.0


def chapter_color(topic: str) -> colors.Color:
    """Return a restrained topic color without changing source wording or status."""
    normalized = topic.casefold()
    topic_terms = (
        ("native", ("native", "ecological")),
        ("pollinator", ("pollinator", "beneficial insect")),
        ("climate", ("climate", "frost", "weather", "microclimate")),
        ("soil", ("soil", "compost", "bed building")),
        ("fruit", ("fruit", "berry", "harvest", "preservation")),
        ("flower", ("flower", "ornamental", "bloom", "bulb")),
        ("vegetable", ("vegetable", "crop", "herb", "edible")),
    )
    for palette_key, terms in topic_terms:
        if any(term in normalized for term in terms):
            return CHAPTER_COLORS[palette_key]
    return ACCENT_COLOR


def month_color(month: str) -> colors.Color:
    """Return a consistent seasonal navigation color for a calendar month."""
    month_names = (
        "january february march april may june july august september october november december"
    ).split()
    normalized = month.casefold()
    if len(normalized) == 3:
        normalized = next(
            (name for name in month_names if name.startswith(normalized)),
            normalized,
        )
    try:
        month_index = month_names.index(normalized)
    except ValueError:
        return ACCENT_COLOR
    return MONTH_COLORS[month_index]


def draw_book_cover(canvas, title: str, subtitle: str, volume: str) -> None:
    """Draw a separate cover page using a generic, non-identifying botanical motif."""
    width, height = BOOK_PAGE_SIZE
    canvas.saveState()
    canvas.setFillColor(PAPER_COLOR)
    canvas.rect(0, 0, width, height, fill=1, stroke=0)
    canvas.setStrokeColor(RULE_COLOR)
    canvas.setLineWidth(0.7)
    canvas.rect(28, 28, width - 56, height - 56, fill=0, stroke=1)
    canvas.setFillColor(ACCENT_COLOR)
    canvas.setFont("Times-Bold", 11)
    canvas.drawCentredString(width / 2, height - 90, volume)
    canvas.setFont("Times-Bold", 25)
    y = height - 145
    for line in simpleSplit(title, "Times-Bold", 25, width - 120):
        canvas.drawCentredString(width / 2, y, line)
        y -= 31
    canvas.setFillColor(INK_COLOR)
    canvas.setFont("Times-Italic", 12)
    y -= 14
    for line in simpleSplit(subtitle, "Times-Italic", 12, width - 130):
        canvas.drawCentredString(width / 2, y, line)
        y -= 17
    canvas.setStrokeColor(ACCENT_COLOR)
    canvas.setLineWidth(0.9)
    center = width / 2
    bottom = 140
    canvas.line(center, bottom, center, bottom + 120)
    for offset in (25, 50, 75, 100):
        for side in (-1, 1):
            path = canvas.beginPath()
            path.moveTo(center, bottom + offset)
            path.curveTo(
                center + side * 15,
                bottom + offset + 22,
                center + side * 42,
                bottom + offset + 19,
                center + side * 45,
                bottom + offset + 25,
            )
            path.curveTo(
                center + side * 33,
                bottom + offset + 2,
                center + side * 15,
                bottom + offset - 2,
                center,
                bottom + offset,
            )
            canvas.drawPath(path, stroke=1, fill=0)
    canvas.setFillColor(INK_COLOR)
    canvas.setFont("Times-Roman", 10)
    canvas.drawCentredString(width / 2, 94, "Errington and Central Vancouver Island")
    canvas.drawCentredString(width / 2, 79, "British Columbia")
    canvas.setFont("Times-Italic", 9)
    canvas.drawCentredString(width / 2, 55, "Working review edition")
    canvas.restoreState()


def volume_styles() -> dict[str, ParagraphStyle]:
    """Paragraph styles shared by the volumes that are built from tabular source data."""
    body = ParagraphStyle(
        "VolBody",
        fontName=BODY_FONT,
        fontSize=BODY_SIZE,
        leading=BODY_SIZE * 1.35,
        textColor=INK_COLOR,
        spaceAfter=6,
    )
    return {
        "title": ParagraphStyle(
            "VolTitle",
            parent=body,
            fontName=DISPLAY_FONT,
            fontSize=28,
            leading=32,
            textColor=ACCENT_COLOR,
            spaceAfter=10,
        ),
        "h1": ParagraphStyle(
            "VolH1",
            parent=body,
            fontName=DISPLAY_FONT,
            fontSize=22,
            leading=26,
            textColor=ACCENT_COLOR,
            spaceBefore=4,
            spaceAfter=8,
            keepWithNext=1,
        ),
        "h2": ParagraphStyle(
            "VolH2",
            parent=body,
            fontName=BODY_BOLD_FONT,
            fontSize=12.5,
            leading=15,
            textColor=ACCENT_COLOR,
            spaceBefore=8,
            spaceAfter=3,
            keepWithNext=1,
        ),
        "body": body,
        "small": ParagraphStyle(
            "VolSmall",
            parent=body,
            fontSize=CAPTION_SIZE,
            leading=CAPTION_SIZE * 1.3,
            textColor=MUTED_COLOR,
            spaceAfter=3,
        ),
        "cell": ParagraphStyle(
            "VolCell", parent=body, fontSize=TABLE_SIZE, leading=TABLE_SIZE * 1.25, spaceAfter=0
        ),
        "cell_head": ParagraphStyle(
            "VolCellHead",
            parent=body,
            fontName=BODY_BOLD_FONT,
            fontSize=TABLE_SIZE,
            leading=TABLE_SIZE * 1.25,
            textColor=colors.white,
            spaceAfter=0,
        ),
    }


def normalize_layout_text(value: str) -> str:
    """Normalize presentation whitespace without changing punctuation or word order."""
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    lines = []
    for line in value.split("\n"):
        indentation = re.match(r"[ \t]*", line).group(0).replace("\t", "    ")
        content = line[len(re.match(r"[ \t]*", line).group(0)) :]
        content = re.sub(r"[ \t\f\v]+", " ", content).rstrip()
        lines.append(indentation + content)
    normalized = "\n".join(lines)
    normalized = re.sub(r"\n{3,}", "\n\n", normalized)
    return normalized.strip()


def add_volume_front_matter(
    story: list, volume_number: str, title: str, description: str, styles: dict
) -> None:
    """Add consistent cover, title, and publication-status pages to a supporting volume."""
    from reportlab.platypus import PageBreak, Paragraph, Spacer

    story.extend(
        [
            Spacer(1, 1),
            PageBreak(),
            Spacer(1, 0.75 * inch),
            Paragraph(title, styles["h1"]),
            Paragraph(f"Volume {volume_number} · {SERIES_TITLE}", styles["small"]),
            Paragraph(description, styles["body"]),
            Paragraph("Publication information", styles["h2"]),
            Paragraph(
                "Working review edition. Verification and approval states remain attached to "
                "the underlying records; this volume does not imply scientific or publication approval.",
                styles["body"],
            ),
            Paragraph(
                "Source attribution and reuse rights are recorded per asset where known. "
                "Unknown or unresolved rights remain explicitly unresolved.",
                styles["body"],
            ),
            PageBreak(),
        ]
    )


def page_chrome(volume_label: str):
    """Return an onPage callback drawing parchment, rules, running header and page number."""

    def draw(canvas, doc) -> None:
        width, height = doc.pagesize
        canvas.saveState()
        canvas.setFillColor(PAPER_COLOR)
        canvas.rect(0, 0, width, height, fill=1, stroke=0)
        canvas.setStrokeColor(RULE_COLOR)
        canvas.setLineWidth(0.5)
        canvas.line(MARGIN_X, height - 0.45 * inch, width - MARGIN_X, height - 0.45 * inch)
        canvas.line(MARGIN_X, 0.48 * inch, width - MARGIN_X, 0.48 * inch)
        canvas.setFillColor(MUTED_COLOR)
        canvas.setFont(BODY_ITALIC_FONT, 9)
        canvas.drawCentredString(
            width / 2, height - 0.38 * inch, f"{SERIES_TITLE} — {volume_label}"
        )
        canvas.setFillColor(INK_COLOR)
        canvas.setFont(BODY_FONT, 9)
        canvas.drawCentredString(width / 2, 0.31 * inch, str(canvas.getPageNumber()))
        canvas.restoreState()

    return draw
