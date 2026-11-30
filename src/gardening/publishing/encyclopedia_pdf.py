from __future__ import annotations

import csv
import hashlib
import html
import json
import posixpath
import re
from pathlib import Path
from urllib.parse import urlsplit

import mistune
from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader, simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    HRFlowable,
    KeepTogether,
    ListFlowable,
    ListItem,
    PageBreak,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from reportlab.platypus import Image as RLImage
from reportlab.platypus.tableofcontents import TableOfContents

from gardening.config import find_repository_root
from gardening.illustrations.publication_gate import approved_assets, keyify
from gardening.publishing import design

TITLE = "Errington Gardening Encyclopedia"
SUBTITLE = "Source transcriptions and working plant registry for Errington, BC"
VERSION = "0.2.0"
PUBLICATION_DATE = "2026-11-22"
OUTPUT_PDF = "publications/components/Errington_Gardening_Encyclopedia.pdf"
OUTPUT_MD = "Errington_Gardening_Encyclopedia_Compiled.md"
COVER_IMAGE = "cover.png"
PLANT_ILLUSTRATIONS_DIR = "plant_illustrations"
PLANT_ILLUSTRATION_EXTENSIONS = (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp")
MONTH_NAMES = frozenset(
    (
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
    )
)
BOOK_PAGE_SIZE = design.BOOK_PAGE_SIZE
PAPER_COLOR = design.PAPER_COLOR
INK_COLOR = design.INK_COLOR
ACCENT_COLOR = design.ACCENT_COLOR
MUTED_COLOR = design.MUTED_COLOR

NOTE_STYLES = (
    ("IndieFlower", colors.HexColor("#304e6c"), 11.5, -1.0),
    ("ArchitectsDaughter", colors.HexColor("#75483a"), 10.5, 0.8),
    ("ReenieBeanie", colors.HexColor("#3d604a"), 15, -0.5),
)
SECTION_NOTES = {
    "Core Handbook": "One sentence in the ledger can save a whole season of guesswork.",
    "Grower's Handbook": "A blank in the log is better than a borrowed number.",
    "Monthly Reference": "Read the source page before carrying a date across to the bed.",
    "Plant Registry": "A familiar common name is a clue, not a botanical identity.",
    "Plant Field Index and Learning Aids": "Keep separate notes for the name, the source, and the result.",
    "Source and Verification Policy": "Evidence should be traceable: page, plant, claim.",
}
MONTH_NOTES = (
    "Check stored roots before planning how much to sow.",
    "Watch buds and soil, but let the forecast set the pace.",
    "When a bed is ready to work, note where it dries first.",
    "Read the forecast, then check the garden before acting.",
    "Harden seedlings a little at a time; watch how each batch responds.",
    "Morning visits catch weeds and loose ties while they are still easy to fix.",
    "Check below the mulch before watering; the surface tells only half the story.",
    "Harvest notes make next year's timing less of a guess.",
    "Compare high and low beds as nights cool; frost can settle unevenly.",
    "Keep harvest records with the bed and sowing date.",
    "Clear only what needs clearing, and note what you leave.",
    "Plan from the beds you tended, not the beds you meant to tend.",
)
INDEX_NOTES = (
    "For {plant}, find the original row before trusting the cross-reference.",
    "Circle the source page if {plant} appears in more than one calendar entry.",
    "No match means unknown—not a no-plant date—for {plant}.",
    "What did the plant look like when you wrote down {plant}?",
)
REGISTRY_NOTES = (
    "Spell it carefully, then check whether {plant} is the right taxon.",
    "Read the review status before {plant} becomes a recommendation.",
    "Can one name really cover all the plants called {plant}?",
    "Record identity and timing as separate observations for {plant}.",
)
CORE_NOTES = {
    1: "The same evening may bring frost to one bed and not the next.",
    2: "Treat the chart as a clue, not a command.",
    3: "Eight-a and eight-b: both printed, neither reconciled.",
    4: "Write down the temperature, the spot, and what was left exposed.",
    5: "A sketch should show more than beds—paths, shade, and taps matter too.",
    6: "A wet heel in the soil is a better clue than a guess at drainage.",
    7: "Write the sowing date and packet source on the label.",
    8: "Feel below the surface before reaching for the hose.",
    9: "Before treating, describe what changed.",
    10: "Watch one plant for a few minutes; count visitors, or simply notice none.",
    11: "A common crop name is no substitute for an accepted botanical name.",
    12: "The catalog must resolve spelling, species, and cultivar separately.",
    13: "What grew, what ripened, what spoiled—keep those notes together.",
    14: "Unverified means unfinished work, not a fact with a pencil beside it.",
    15: "Do not turn regional coverage into a local promise.",
    16: "Follow the claim to a page, a plant, and a reliable source.",
}
PRACTICE_NOTES = {
    "Core Handbook": {
        "Observe before assigning a microclimate": (
            "Watch water, wind, and shade before choosing where a plant belongs."
        ),
        "Succession planning and the garden ledger": (
            "A labeled trial teaches more than a crowded bed."
        ),
        "Work soil at the right moisture": "If soil smears, set the spade aside.",
        "Decide whether to water": "Check soil before checking schedules.",
        "A repeatable diagnostic method": "Identify before you intervene.",
    },
    "Grower's Handbook": {
        "Walk the site before laying out beds": "Plan paths before planting.",
        "Soil texture, structure, and pH": "Feel first. Fix later.",
        "Nutrition and water": "Water roots, not routines.",
        "A field decision path": "Observe, record, respond.",
        "Diseases, insects, weeds, and visitors": "Identify before you intervene.",
    },
}
IN_TEXT_FIGURES = {
    "Core Handbook": {
        "Spring frost decision routine": "FIG-037",
        "Observe before assigning a microclimate": "FIG-038",
        "Access, mature size, and bed layout": "FIG-039",
        "Work soil at the right moisture": "FIG-040",
        "Diagnose before amending": "FIG-041",
        "Decide whether to water": "FIG-042",
        "Indoor seed-starting sequence": "FIG-043",
        "Raised-bed design and volume calculation": "FIG-047",
        "Succession planning and the garden ledger": "FIG-048",
        "A repeatable diagnostic method": "FIG-052",
        "10. Pollinator-Supportive Gardening On Eastern Vancouver Island": "FIG-054",
        "Storage": "FIG-055",
        "Transplanting checklist": "FIG-045",
    },
    "Grower's Handbook": {
        "Seed starting and transplanting": "FIG-044",
        "Nutrition and water": "FIG-053",
        "Irrigation and water quality": "FIG-046",
        "Rotation, intercropping, and companions": "FIG-049",
        "Compost and soil life": "FIG-050",
        "Diseases, insects, weeds, and visitors": "FIG-051",
        "Copyable grower logs": "FIG-056",
        "Cuttings, division, and grafting": "FIG-057",
    },
}
NOTE_LABELS = (
    "Field note: ",
    "Garden rule: ",
    "Record this: ",
    "Seasonal reminder: ",
    "In the margin: ",
)

SOURCE_FILES = [
    (
        "Core Handbook",
        "ERRINGTON_GARDENING_ENCYCLOPEDIA_MANUSCRIPT.md",
        "Gardening foundations, Errington context, and source limitations.",
    ),
    (
        "Grower's Handbook",
        "ERRINGTON_GROWER_HANDBOOK.md",
        "Practical skills, a plant-profile template, and field records.",
    ),
    (
        "Monthly Reference",
        "ERRINGTON_MONTHLY_REFERENCE.md",
        "Source calendar transcriptions grouped by month and labeled for review.",
    ),
    (
        "Plant Registry",
        "ERRINGTON_PLANT_CATALOG.md",
        "Stable plant records and independent verification states.",
    ),
    (
        "Plant Field Index and Learning Aids",
        "ERRINGTON_COMPLETE_SUPPLEMENT.md",
        "Plant-by-plant calendar cross-references, claim notes, educational figure concepts, and practical examples.",
    ),
    (
        "Source and Verification Policy",
        "docs/SOURCE_POLICY.md",
        "Source hierarchy, evidence types, and publication status.",
    ),
]

REPLACEMENTS = {
    "🌍": "[Indoor Sow]",
    "🌿": "[Direct Sow]",
    "🌾": "[Harvest]",
    "🌸": "[Bloom]",
    "❄": "[Frost Risk]",
    "✄": "[Prune/Deadhead]",
    "🍅": "[Plant Bulb/Tuber]",
    "🌲": "[Overwinter/Mulch]",
    "💡": "[Tips]",
    "📖": "[Guide]",
    "📌": "[Legend]",
    "🏞": "[Climate]",
    "✓": "-",
    " ": " ",
}

MARKDOWN = mistune.create_markdown(
    renderer="ast",
    plugins=["table", "strikethrough", "url"],
)


def register_font(
    font_name: str, regular_path: Path, bold_path: Path | None = None
) -> tuple[str, str]:
    pdfmetrics.registerFont(TTFont(font_name, str(regular_path)))
    if bold_path and bold_path.exists():
        bold_name = f"{font_name}Bold"
        pdfmetrics.registerFont(TTFont(bold_name, str(bold_path)))
        return font_name, bold_name
    return font_name, font_name


def register_fonts() -> dict[str, str]:
    font_dir = find_repository_root(__file__) / "fonts"
    regular = "ReenieBeanie"
    pdfmetrics.registerFont(TTFont(regular, str(font_dir / "ReenieBeanie.ttf")))
    pdfmetrics.registerFont(TTFont("BookText", str(font_dir / "ReenieBeanie.ttf")))
    pdfmetrics.registerFont(TTFont("BookItalic", str(font_dir / "ReenieBeanie.ttf")))
    pdfmetrics.registerFont(TTFont("BookBoldItalic", str(font_dir / "ReenieBeanie.ttf")))
    pdfmetrics.registerFont(TTFont("IndieFlower", str(font_dir / "IndieFlower-Regular.ttf")))
    pdfmetrics.registerFont(
        TTFont("ArchitectsDaughter", str(font_dir / "ArchitectsDaughter-Regular.ttf"))
    )
    pdfmetrics.registerFontFamily(
        regular,
        normal=regular,
        bold=regular,
        italic=regular,
        boldItalic=regular,
    )
    return {
        "display": regular,
        "display_bold": regular,
        "body": "Times-Roman",
        "body_bold": "Times-Bold",
    }


def sanitize(text: str) -> str:
    for old, new in REPLACEMENTS.items():
        text = text.replace(old, new)
    text = design.normalize_layout_text(text)
    return text.strip()


def paragraph_text(text: str) -> str:
    return html.escape(text, quote=True)


def normalize_key(text: str) -> str:
    return re.sub(r"[^A-Z0-9]+", "_", text.upper()).strip("_")


def _rebase_source_links(text: str, source_path: str) -> str:
    source_directory = Path(source_path).parent
    if source_directory == Path("."):
        return text

    def replace(match: re.Match[str]) -> str:
        target = match.group("target")
        parsed = urlsplit(target)
        if parsed.scheme or parsed.netloc or not parsed.path:
            return match.group(0)
        path = posixpath.normpath((source_directory / parsed.path).as_posix())
        rebased = parsed._replace(path=path).geturl()
        return f"]({rebased}"

    return re.sub(r"\]\((?P<target>[^)\s]+)", replace, text)


def load_sections(base_dir: Path) -> list[dict[str, str]]:
    sections: list[dict[str, str]] = []
    for title, file_name, deck in SOURCE_FILES:
        text = sanitize((base_dir / file_name).read_text(encoding="utf-8"))
        text = _rebase_source_links(text, file_name)
        sections.append({"title": title, "file_name": file_name, "deck": deck, "text": text})
    return sections


def compile_markdown(base_dir: Path, sections: list[dict[str, str]]) -> str:
    blocks = [f"# {TITLE}", "", SUBTITLE, ""]
    for section in sections:
        blocks.extend([f"# {section['title']}", "", section["text"], ""])
    compiled = "\n".join(blocks).strip() + "\n"
    (base_dir / OUTPUT_MD).write_text(compiled, encoding="utf-8")
    return compiled


def build_styles(fonts: dict[str, str]) -> dict[str, ParagraphStyle]:
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "CoverTitle",
            parent=styles["Title"],
            fontName=fonts["display_bold"],
            fontSize=23,
            leading=27,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#243126"),
            spaceAfter=14,
        )
    )
    styles.add(
        ParagraphStyle(
            "CoverSub",
            parent=styles["Normal"],
            fontName=fonts["body"],
            fontSize=10,
            leading=13,
            alignment=TA_CENTER,
            textColor=MUTED_COLOR,
            spaceAfter=5,
        )
    )
    styles.add(
        ParagraphStyle(
            "FrontMatterHeading",
            parent=styles["Heading1"],
            fontName=fonts["display_bold"],
            fontSize=16,
            leading=20,
            alignment=TA_CENTER,
            textColor=ACCENT_COLOR,
            spaceAfter=10,
        )
    )
    styles.add(
        ParagraphStyle(
            "SectionKicker",
            parent=styles["Normal"],
            fontName=fonts["body_bold"],
            fontSize=8.5,
            leading=10,
            alignment=TA_CENTER,
            textColor=MUTED_COLOR,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "SectionTitle",
            parent=styles["Heading1"],
            fontName=fonts["display_bold"],
            fontSize=19,
            leading=23,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#233628"),
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "SectionDeck",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=10,
            leading=14,
            alignment=TA_CENTER,
            textColor=MUTED_COLOR,
            spaceAfter=12,
        )
    )
    styles.add(
        ParagraphStyle(
            "H1",
            parent=styles["Heading1"],
            fontName=fonts["display_bold"],
            fontSize=16,
            leading=20,
            spaceBefore=14,
            spaceAfter=6,
            textColor=colors.HexColor("#223528"),
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "H2",
            parent=styles["Heading2"],
            fontName=fonts["display_bold"],
            fontSize=12.5,
            leading=15,
            spaceBefore=11,
            spaceAfter=4,
            textColor=ACCENT_COLOR,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "H3",
            parent=styles["Heading3"],
            fontName=fonts["body_bold"],
            fontSize=10,
            leading=12.5,
            spaceBefore=8,
            spaceAfter=3,
            textColor=INK_COLOR,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "Lead",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=10.8,
            leading=15,
            alignment=TA_JUSTIFY,
            textColor=INK_COLOR,
            spaceAfter=7,
        )
    )
    styles.add(
        ParagraphStyle(
            "TocLead",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=9,
            leading=11,
            textColor=INK_COLOR,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "Body",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.BODY_SIZE,
            leading=design.BODY_SIZE * 1.28,
            alignment=TA_JUSTIFY,
            textColor=INK_COLOR,
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            "BulletItem",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.BODY_SIZE,
            leading=design.BODY_SIZE * 1.22,
            leftIndent=14,
            firstLineIndent=-8,
            spaceAfter=2,
            textColor=INK_COLOR,
        )
    )
    styles.add(
        ParagraphStyle(
            "Caption",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.CAPTION_SIZE,
            leading=design.CAPTION_SIZE * 1.2,
            alignment=TA_CENTER,
            textColor=MUTED_COLOR,
            spaceAfter=8,
        )
    )
    styles.add(
        ParagraphStyle(
            "TocEntry",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.CAPTION_SIZE,
            leading=design.CAPTION_SIZE * 1.2,
            textColor=INK_COLOR,
            spaceAfter=1,
        )
    )
    styles.add(
        ParagraphStyle(
            "TocSubEntry",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.CAPTION_SIZE,
            leading=design.CAPTION_SIZE * 1.15,
            leftIndent=16,
            textColor=MUTED_COLOR,
            spaceAfter=0,
        )
    )
    styles.add(
        ParagraphStyle(
            "TableHeader",
            parent=styles["BodyText"],
            fontName=fonts["body_bold"],
            fontSize=design.TABLE_SIZE,
            leading=design.TABLE_SIZE * 1.2,
            textColor=ACCENT_COLOR,
        )
    )
    styles.add(
        ParagraphStyle(
            "TableCell",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=design.TABLE_SIZE,
            leading=design.TABLE_SIZE * 1.2,
            textColor=INK_COLOR,
        )
    )
    styles.add(
        ParagraphStyle(
            "Quote",
            parent=styles["BodyText"],
            fontName=fonts["body"],
            fontSize=9,
            leading=12,
            leftIndent=16,
            rightIndent=12,
            textColor=ACCENT_COLOR,
            spaceAfter=6,
        )
    )
    styles.add(
        ParagraphStyle(
            "CodeBlock",
            parent=styles["BodyText"],
            fontName="Courier",
            fontSize=7.5,
            leading=9,
            leftIndent=10,
            backColor=colors.HexColor("#f0eee7"),
            spaceAfter=5,
        )
    )
    return styles


def make_cover_image(image_path: Path, max_width: float, max_height: float) -> RLImage:
    cover = ImageReader(str(image_path))
    image_width, image_height = cover.getSize()
    scale = min(max_width / image_width, max_height / image_height)
    flowable = RLImage(str(image_path), width=image_width * scale, height=image_height * scale)
    flowable.hAlign = "CENTER"
    return flowable


def make_local_image(image_path: Path, max_width: float, max_height: float) -> RLImage:
    image_reader = ImageReader(str(image_path))
    image_width, image_height = image_reader.getSize()
    scale = min(max_width / image_width, max_height / image_height)
    flowable = RLImage(str(image_path), width=image_width * scale, height=image_height * scale)
    flowable.hAlign = "CENTER"
    return flowable


def add_candidate_figure(
    story: list,
    styles: dict[str, ParagraphStyle],
    figure_id: str,
    doc_width: float,
    base_dir: Path,
) -> None:
    manifest_path = base_dir / "educational_figures" / "figure_manifest.csv"
    if not manifest_path.is_file():
        raise FileNotFoundError(f"Educational figure manifest is missing: {manifest_path}")
    with manifest_path.open(encoding="utf-8-sig", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row.get("figure_id") == figure_id]
    if len(rows) != 1:
        raise ValueError(f"Expected exactly one manifest row for {figure_id}; found {len(rows)}.")
    row = rows[0]
    if row.get("approval_status") != "CANDIDATE_SOURCE_REVIEW_PENDING":
        raise ValueError(
            f"{figure_id} is not in the expected candidate state; update publication handling."
        )
    image_path = (base_dir / "educational_figures" / row["filename"]).resolve()
    if not image_path.is_relative_to(base_dir.resolve()) or not image_path.is_file():
        raise FileNotFoundError(
            f"Candidate figure file is missing or outside the repository: {image_path}"
        )
    image_hash = hashlib.sha256(image_path.read_bytes()).hexdigest()
    if image_hash != row.get("sha256"):
        raise ValueError(f"Candidate figure checksum mismatch: {figure_id}")
    sidecar_path = image_path.with_suffix(".json")
    if not sidecar_path.is_file():
        raise FileNotFoundError(f"Candidate figure sidecar is missing: {sidecar_path}")
    sidecar = json.loads(sidecar_path.read_text(encoding="utf-8"))
    if (
        sidecar.get("figure_id") != figure_id
        or sidecar.get("image_sha256") != image_hash
        or sidecar.get("approval_status") != "not-approved"
        or sidecar.get("status") != "candidate-pending-review"
    ):
        raise ValueError(f"Candidate figure provenance is inconsistent: {figure_id}")
    image = make_local_image(image_path, doc_width * 0.9, 3.35 * inch)
    story.extend(
        [
            Spacer(1, 0.06 * inch),
            image,
            Paragraph(
                f"{figure_id} — {paragraph_text(row['title'])}. {paragraph_text(row['caption'])}",
                styles["Caption"],
            ),
            Paragraph(
                f"Description: {paragraph_text(row['accessibility_text'])}",
                styles["Caption"],
            ),
            Paragraph(
                "Technical candidate; source and independent human review pending. "
                "Not an approved recommendation or diagnostic.",
                styles["Caption"],
            ),
            Spacer(1, 0.08 * inch),
        ]
    )


def load_plant_illustrations(base_dir: Path) -> dict[str, Path]:
    illustrations_dir = base_dir / PLANT_ILLUSTRATIONS_DIR
    manifest_path = illustrations_dir / "illustration_manifest.csv"
    if not manifest_path.exists():
        raise FileNotFoundError(f"Required illustration manifest is missing: {manifest_path}")
    import csv

    reviewed_assets = approved_assets(illustrations_dir)
    illustration_map: dict[str, Path] = {}
    seen_plant_ids: set[str] = set()
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("approval_status") != "approved":
                continue
            plant_id = row.get("plant_id", "").strip()
            if not plant_id or plant_id in seen_plant_ids:
                raise ValueError(
                    f"Missing or duplicate approved illustration plant ID: {plant_id!r}"
                )
            seen_plant_ids.add(plant_id)
            filename = row.get("filename", "")
            image_name = Path(filename)
            if (
                image_name.name != filename
                or image_name.suffix.lower() not in PLANT_ILLUSTRATION_EXTENSIONS
            ):
                raise ValueError(f"Invalid approved illustration filename: {filename!r}")
            image_path = illustrations_dir / image_name
            if not image_path.is_file():
                raise FileNotFoundError(
                    f"Approved illustration for {plant_id} is missing: {image_path}"
                )
            if reviewed_assets.get(keyify(image_name.stem)) != image_path:
                raise ValueError(
                    f"Approved illustration for {plant_id} lacks valid matching evidence "
                    "and human-review sidecar."
                )
            expected_id = f"plant-{keyify(image_name.stem).lower().replace('_', '-')}"
            if plant_id != expected_id:
                raise ValueError(
                    f"Approved illustration {filename} does not match plant ID {plant_id}."
                )
            illustration_map[plant_id] = image_path
    return illustration_map


def add_cover(story: list, base_dir: Path, doc_width: float, doc_height: float) -> None:
    cover_path = base_dir / COVER_IMAGE
    if not cover_path.exists():
        raise FileNotFoundError(f"Missing required cover image: {cover_path}")
    story.append(make_cover_image(cover_path, doc_width, doc_height))
    story.append(PageBreak())


def add_front_matter(story: list, styles: dict[str, ParagraphStyle]) -> None:
    story.append(
        Paragraph(
            f"Version {VERSION} · {PUBLICATION_DATE} · Errington Gardening Encyclopedia project",
            styles["Caption"],
        )
    )
    story.append(
        Paragraph(
            "Working reference, not approved for publication. Calendar entries are source "
            "transcriptions; taxonomy, profiles, and local timing remain unverified unless noted.",
            styles["TocLead"],
        )
    )
    story.append(
        Paragraph(
            "The handwritten-style notes are editorial design additions, not historical "
            "annotations or independent evidence.",
            styles["TocLead"],
        )
    )
    story.append(Paragraph("Contents", styles["FrontMatterHeading"]))
    toc = TableOfContents()
    toc.levelStyles = [
        styles["TocEntry"],
        styles["TocSubEntry"],
    ]
    toc.dotsMinLevel = 0
    story.append(toc)
    story.append(PageBreak())


class GardenNote(Flowable):
    def __init__(self, text: str, variant: int) -> None:
        super().__init__()
        self.text = NOTE_LABELS[variant % len(NOTE_LABELS)] + text
        self.font, self.ink, self.font_size, self.angle = NOTE_STYLES[variant % len(NOTE_STYLES)]
        self.variant = variant
        self.indent = 12 + (variant % 3) * 11
        self.lines: list[str] = []

    def wrap(self, avail_width: float, avail_height: float) -> tuple[float, float]:
        self.width = avail_width
        self.lines = simpleSplit(
            self.text, self.font, self.font_size, avail_width - self.indent - 20
        )
        self.height = len(self.lines) * (self.font_size + 3) + 15
        return self.width, self.height

    def draw(self) -> None:
        self.canv.saveState()
        self.canv.translate(self.indent, self.height - self.font_size - 4)
        self.canv.rotate(self.angle)
        self.canv.setFillColor(self.ink)
        self.canv.setStrokeColor(self.ink)
        self.canv.setLineWidth(0.45)
        self.canv.line(-7, 2, -4, -self.font_size * len(self.lines))
        self.canv.setFont(self.font, self.font_size)
        for index, line in enumerate(self.lines):
            self.canv.drawString(0, -index * (self.font_size + 3), line)
        if self.variant % 3 == 1:
            baseline = -(len(self.lines) - 1) * (self.font_size + 3)
            self.canv.line(1, baseline - 3, 35, baseline - 3.5)
        self.canv.restoreState()


class TopicRule(Flowable):
    def __init__(self, width: float, color: colors.Color) -> None:
        super().__init__()
        self.width = width
        self.height = 5
        self.color = color

    def draw(self) -> None:
        self.canv.saveState()
        self.canv.setStrokeColor(design.RULE_COLOR)
        self.canv.setLineWidth(0.7)
        self.canv.line(0, 1, self.width, 1)
        self.canv.setStrokeColor(self.color)
        self.canv.setLineWidth(2.2)
        self.canv.line(0, 1, min(34, self.width), 1)
        self.canv.restoreState()


def add_section_opener(
    story: list,
    styles: dict[str, ParagraphStyle],
    section: dict[str, str],
    heading: Paragraph,
    index: int,
) -> None:
    story.append(Spacer(1, 0.55 * inch))
    story.append(Paragraph("Errington Encyclopedia", styles["SectionKicker"]))
    heading.style = ParagraphStyle(
        f"SectionTitle-{index}",
        parent=styles["SectionTitle"],
        textColor=design.chapter_color(section["title"]),
    )
    story.append(heading)
    story.append(Paragraph(paragraph_text(section["deck"]), styles["SectionDeck"]))
    story.append(GardenNote(SECTION_NOTES[section["title"]], index))
    story.append(PageBreak())


def add_plant_illustration(
    story: list,
    styles: dict[str, ParagraphStyle],
    image_path: Path,
    doc_width: float,
) -> None:
    story.append(Spacer(1, 0.1 * inch))
    story.append(make_local_image(image_path, doc_width * 0.95, 5.5 * inch))
    story.append(Spacer(1, 0.05 * inch))
    story.append(
        Paragraph(
            f"Scientific illustration asset: {paragraph_text(image_path.name)}", styles["Caption"]
        )
    )


def add_markdown_lines(
    story: list,
    styles: dict[str, ParagraphStyle],
    section_title: str,
    text: str,
    plant_illustrations: dict[str, Path],
    doc_width: float,
    base_dir: Path,
) -> None:
    approved_illustration_paths = {path.resolve() for path in plant_illustrations.values()}

    def markdown_image(node: dict) -> tuple[RLImage | None, str]:
        image_url = node.get("attrs", {}).get("url", "")
        image_parts = urlsplit(image_url)
        if image_parts.scheme or image_parts.netloc:
            raise ValueError(
                f"External Markdown images are not supported in publications: {image_url}"
            )
        image_path = (base_dir / image_parts.path).resolve()
        if not image_path.is_relative_to(base_dir.resolve()):
            raise ValueError(f"Markdown image path escapes the publication root: {image_url}")
        if not image_path.is_file():
            raise FileNotFoundError(f"Markdown image is missing: {image_path}")
        if image_path not in approved_illustration_paths:
            return None, inline(node.get("children", []))
        if "educational_figures" in image_path.parts:
            max_width, max_height = doc_width * 0.9, 3.5 * inch
        else:
            max_width, max_height = doc_width * 0.72, 4.2 * inch
        return make_local_image(image_path, max_width, max_height), inline(node.get("children", []))

    def inline(nodes: list[dict]) -> str:
        output = []
        for node in nodes:
            kind = node["type"]
            if kind in {"text", "inline_html"}:
                output.append(paragraph_text(node.get("raw", "")))
            elif kind == "softbreak":
                output.append(" ")
            elif kind == "linebreak":
                output.append("<br/>")
            elif kind == "strong":
                output.append(f"<b>{inline(node.get('children', []))}</b>")
            elif kind == "emphasis":
                output.append(f"<i>{inline(node.get('children', []))}</i>")
            elif kind == "strikethrough":
                output.append(f"<strike>{inline(node.get('children', []))}</strike>")
            elif kind == "codespan":
                output.append(f'<font name="Courier">{paragraph_text(node.get("raw", ""))}</font>')
            elif kind == "link":
                target = paragraph_text(node.get("attrs", {}).get("url", ""))
                label = inline(node.get("children", []))
                if urlsplit(target).scheme in {"http", "https", "mailto"}:
                    output.append(f'<link href="{target}">{label}</link>')
                else:
                    output.append(label)
            elif kind == "image":
                output.append(inline(node.get("children", [])))
            else:
                output.append(inline(node.get("children", [])))
        return "".join(output)

    def paragraph(nodes: list[dict], style_name: str) -> Paragraph:
        return Paragraph(inline(nodes), styles[style_name])

    def paragraph_content(nodes: list[dict]) -> None:
        text_nodes: list[dict] = []
        for node in nodes:
            if node["type"] != "image":
                text_nodes.append(node)
                continue
            if text_nodes and inline(text_nodes).strip():
                story.append(paragraph(text_nodes, "Body"))
            text_nodes = []
            image, alt_text = markdown_image(node)
            story.append(Spacer(1, 0.04 * inch))
            if image is None:
                story.append(
                    Paragraph(
                        "Artwork withheld pending independent botanical and rights review.",
                        styles["Caption"],
                    )
                )
            else:
                story.append(image)
            if image is not None and alt_text.strip():
                story.append(Paragraph(paragraph_text(alt_text), styles["Caption"]))
            story.append(Spacer(1, 0.06 * inch))
        if text_nodes and inline(text_nodes).strip():
            story.append(paragraph(text_nodes, "Body"))

    def list_flowable(token: dict, depth: int = 0) -> ListFlowable:
        ordered = token.get("attrs", {}).get("ordered", False)
        items = []
        for item in token.get("children", []):
            child_flowables = []
            for child in item.get("children", []):
                if child["type"] in {"block_text", "paragraph"}:
                    child_flowables.append(paragraph(child.get("children", []), "BulletItem"))
                elif child["type"] == "list":
                    child_flowables.append(list_flowable(child, depth + 1))
                elif child["type"] == "block_code":
                    child_flowables.append(Preformatted(child.get("raw", ""), styles["CodeBlock"]))
            items.append(ListItem(child_flowables or [Spacer(1, 1)]))
        return ListFlowable(
            items,
            bulletType="1" if ordered else "bullet",
            leftIndent=16 + depth * 12,
            bulletFontName=styles["BulletItem"].fontName,
            bulletFontSize=8,
            bulletColor=ACCENT_COLOR,
            spaceAfter=5,
        )

    def token_text_length(token: dict) -> int:
        raw = token.get("raw")
        if isinstance(raw, str):
            return len(raw)
        return sum(
            token_text_length(child)
            for child in token.get("children", [])
            if isinstance(child, dict)
        )

    ast = MARKDOWN(text)
    note_index = 0
    heading_count = 0
    heading_style_index = 0
    for token in ast:
        kind = token["type"]
        if kind == "blank_line":
            continue
        if kind == "heading":
            level = token.get("attrs", {}).get("level", 1)
            style_name = "H1" if level == 1 else "H2" if level == 2 else "H3"
            heading_text = inline(token.get("children", []))
            heading_style_index += 1
            color = (
                design.month_color(heading_text)
                if level == 2
                and section_title == "Monthly Reference"
                and heading_text in MONTH_NAMES
                else design.chapter_color(heading_text)
            )
            heading_style = ParagraphStyle(
                f"{style_name}-{heading_style_index}",
                parent=styles[style_name],
                textColor=color,
            )
            heading = Paragraph(heading_text, heading_style)
            if level == 2:
                story.append(TopicRule(doc_width, color))
            if level == 2 and section_title == "Monthly Reference" and heading_text in MONTH_NAMES:
                heading._toc_level = 1
            story.append(heading)
            note_text: str | None = None
            if level == 2 and section_title == "Monthly Reference" and heading_text in MONTH_NAMES:
                note_text = MONTH_NOTES[note_index % len(MONTH_NOTES)]
            elif level == 3 and section_title in (
                "Plant Registry",
                "Plant Field Index and Learning Aids",
            ):
                heading_count += 1
                if heading_count % 5 == 1:
                    notes = REGISTRY_NOTES if section_title == "Plant Registry" else INDEX_NOTES
                    note_text = notes[note_index % len(notes)].format(plant=heading.getPlainText())
            elif level == 2 and section_title == "Core Handbook":
                match = re.match(r"(\d+)\.", heading.getPlainText())
                if match:
                    note_text = CORE_NOTES.get(int(match.group(1)))
            if note_text is None and level == 3:
                note_text = PRACTICE_NOTES.get(section_title, {}).get(heading_text)
            if note_text is not None:
                story.append(GardenNote(note_text, note_index))
                note_index += 1
            figure_id = IN_TEXT_FIGURES.get(section_title, {}).get(heading_text)
            if figure_id is not None:
                add_candidate_figure(story, styles, figure_id, doc_width, base_dir)
            if level == 3 and section_title == "Plant Registry":
                plant_key = (
                    f"plant-{normalize_key(heading.getPlainText()).lower().replace('_', '-')}"
                )
                image_path = plant_illustrations.get(plant_key)
                if image_path is not None:
                    add_plant_illustration(story, styles, image_path, doc_width)
        elif kind == "paragraph":
            paragraph_content(token.get("children", []))
        elif kind == "block_text":
            story.append(paragraph(token.get("children", []), "Body"))
        elif kind == "list":
            flowable = list_flowable(token)
            item_count = len(token.get("children", []))
            text_length = token_text_length(token)
            previous = story[-1] if story and isinstance(story[-1], Paragraph) else None
            if (
                item_count <= 3
                and text_length <= 360
                and previous is not None
                and len(previous.getPlainText()) <= 700
            ):
                story.pop()
                story.append(KeepTogether([previous, flowable]))
            elif item_count <= 3 and text_length <= 360:
                story.append(KeepTogether([flowable]))
            else:
                story.append(flowable)
        elif kind == "table":
            table_rows = []
            for row in token.get("children", []):
                if row["type"] == "table_head":
                    table_rows.append(
                        [
                            paragraph(cell.get("children", []), "TableHeader")
                            for cell in row.get("children", [])
                        ]
                    )
                elif row["type"] == "table_body":
                    for table_row in row.get("children", []):
                        table_rows.append(
                            [
                                paragraph(cell.get("children", []), "TableCell")
                                for cell in table_row.get("children", [])
                            ]
                        )
            if table_rows:
                column_count = max(len(row) for row in table_rows)
                table = Table(
                    table_rows,
                    colWidths=[doc_width / column_count] * column_count,
                    repeatRows=1,
                    hAlign="LEFT",
                )
                table.setStyle(
                    TableStyle(
                        [
                            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e7eadf")),
                            ("TEXTCOLOR", (0, 0), (-1, 0), ACCENT_COLOR),
                            ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbb99b")),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("LEFTPADDING", (0, 0), (-1, -1), 5),
                            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
                            ("TOPPADDING", (0, 0), (-1, -1), 4),
                            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                        ]
                    )
                )
                story.append(table)
                story.append(Spacer(1, 0.08 * inch))
        elif kind == "block_quote":
            for child in token.get("children", []):
                if child["type"] == "paragraph":
                    story.append(paragraph(child.get("children", []), "Quote"))
        elif kind == "block_code":
            story.append(Preformatted(token.get("raw", ""), styles["CodeBlock"]))
        elif kind == "thematic_break":
            story.append(HRFlowable(width="100%", thickness=0.5, color=colors.HexColor("#cbb99b")))


class EncyclopediaDocument(SimpleDocTemplate):
    def afterFlowable(self, flowable) -> None:
        level = getattr(flowable, "_toc_level", None)
        if level is None or not isinstance(flowable, Paragraph):
            return
        title = flowable.getPlainText().strip()
        if not title:
            return
        key = getattr(flowable, "_bookmark_key", None)
        if key:
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=level, closed=level > 0)
            self.notify("TOCEntry", (level, title, self.page, key))


def draw_cover(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(PAPER_COLOR)
    canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)
    canvas.setStrokeColor(colors.HexColor("#927f61"))
    canvas.setLineWidth(1.2)
    canvas.rect(
        0.35 * inch,
        0.35 * inch,
        doc.pagesize[0] - 0.7 * inch,
        doc.pagesize[1] - 0.7 * inch,
        fill=0,
        stroke=1,
    )
    canvas.setLineWidth(0.4)
    canvas.rect(
        0.5 * inch, 0.5 * inch, doc.pagesize[0] - inch, doc.pagesize[1] - inch, fill=0, stroke=1
    )
    canvas.restoreState()


def draw_page_chrome(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFillColor(PAPER_COLOR)
    canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)
    canvas.setFillColor(colors.HexColor("#efe5d2"))
    canvas.rect(0, 0, 0.13 * inch, doc.pagesize[1], fill=1, stroke=0)
    canvas.rect(doc.pagesize[0] - 0.1 * inch, 0, 0.1 * inch, doc.pagesize[1], fill=1, stroke=0)
    canvas.setStrokeColor(colors.HexColor("#e4d7bf"))
    canvas.setLineWidth(0.7)
    canvas.line(0.16 * inch, 0.2 * inch, 0.16 * inch, doc.pagesize[1] - 0.2 * inch)
    canvas.line(
        doc.pagesize[0] - 0.16 * inch,
        0.2 * inch,
        doc.pagesize[0] - 0.16 * inch,
        doc.pagesize[1] - 0.2 * inch,
    )
    canvas.setStrokeColor(colors.HexColor("#cbb99b"))
    canvas.setLineWidth(0.5)
    canvas.line(
        doc.leftMargin,
        doc.pagesize[1] - 0.45 * inch,
        doc.pagesize[0] - doc.rightMargin,
        doc.pagesize[1] - 0.45 * inch,
    )
    canvas.line(doc.leftMargin, 0.48 * inch, doc.pagesize[0] - doc.rightMargin, 0.48 * inch)
    canvas.setFillColor(MUTED_COLOR)
    canvas.setFont("BookItalic", 7.5)
    canvas.drawCentredString(
        doc.pagesize[0] / 2, doc.pagesize[1] - 0.35 * inch, "Errington Gardening Encyclopedia"
    )
    canvas.setFillColor(INK_COLOR)
    canvas.setFont("BookText", 8)
    canvas.drawCentredString(doc.pagesize[0] / 2, 0.31 * inch, str(canvas.getPageNumber()))
    canvas.restoreState()


def build_pdf(base_dir: Path) -> Path:
    rl_config.invariant = 1
    fonts = register_fonts()
    styles = build_styles(fonts)
    sections = load_sections(base_dir)
    compile_markdown(base_dir, sections)
    plant_illustrations = load_plant_illustrations(base_dir)
    output_path = base_dir / OUTPUT_PDF
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = EncyclopediaDocument(
        str(output_path),
        pagesize=BOOK_PAGE_SIZE,
        rightMargin=design.MARGIN_X,
        leftMargin=design.MARGIN_X,
        topMargin=design.MARGIN_TOP,
        bottomMargin=design.MARGIN_BOTTOM,
        title=TITLE,
        author="Errington Gardening Encyclopedia Editorial Project",
        subject="Working gardening reference for Errington, British Columbia",
        keywords="Errington, Vancouver Island, gardening, source-transcribed calendar",
    )
    doc_width = doc.width
    story: list = []
    add_cover(story, base_dir, doc.width, doc.height)
    add_front_matter(story, styles)
    heading_index = 0
    for index, section in enumerate(sections):
        section_heading = Paragraph(paragraph_text(section["title"]), styles["SectionTitle"])
        section_heading._toc_level = 0
        section_heading._bookmark_key = f"section-{index + 1}"
        add_section_opener(story, styles, section, section_heading, index)
        add_markdown_lines(
            story,
            styles,
            section["title"],
            section["text"],
            plant_illustrations,
            doc_width,
            base_dir,
        )
        for flowable in story:
            if (
                isinstance(flowable, Paragraph)
                and hasattr(flowable, "_toc_level")
                and not hasattr(flowable, "_bookmark_key")
            ):
                heading_index += 1
                flowable._bookmark_key = f"heading-{heading_index}"
        if index < len(sections) - 1:
            story.append(PageBreak())
    doc.multiBuild(story, onFirstPage=draw_cover, onLaterPages=draw_page_chrome)
    return output_path


def main() -> None:
    base_dir = find_repository_root(__file__)
    output_path = build_pdf(base_dir)
    print(output_path.name)


if __name__ == "__main__":
    main()
