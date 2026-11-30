"""Build the monthly guide and illustrated directory from authoritative source data."""

from __future__ import annotations

import csv
import hashlib
import json
from pathlib import Path
from xml.sax.saxutils import escape

from reportlab import rl_config
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Flowable,
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from gardening.config import find_repository_root
from gardening.normalization.registry import entry_aliases, registry_aliases
from gardening.publishing import design
from gardening.publishing.calendar_symbols import SOURCE_LEGEND, tokenize
from gardening.publishing.combined_pdf import build_combined_pdf
from gardening.publishing.encyclopedia_pdf import load_plant_illustrations
from gardening.publishing.practical_profiles import (
    load_practical_profiles,
    practical_profile_status,
)

BASE_DIR = find_repository_root(__file__)
# Reproducible PDFs (fixed dates and IDs) so rebuilds only change when content changes.
rl_config.invariant = 1
MONTHS = (
    "JANUARY",
    "FEBRUARY",
    "MARCH",
    "APRIL",
    "MAY",
    "JUNE",
    "JULY",
    "AUGUST",
    "SEPTEMBER",
    "OCTOBER",
    "NOVEMBER",
    "DECEMBER",
)
FONT_NAME = "ReenieBeanie"
FONT_PATH = BASE_DIR / "fonts" / "ReenieBeanie.ttf"
pdfmetrics.registerFont(TTFont(FONT_NAME, str(FONT_PATH)))


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_plant_candidates(base_dir: Path) -> dict[str, tuple[Path, dict[str, str]]]:
    manifest = base_dir / "plant_illustrations" / "concept_candidates" / "candidate_manifest.csv"
    if not manifest.is_file():
        return {}
    candidates: dict[str, tuple[Path, dict[str, str]]] = {}
    with manifest.open("r", encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            plant_id = (row.get("plant_id") or "").strip()
            filename = (row.get("filename") or "").strip()
            if not plant_id or not filename:
                continue
            path = manifest.parent / filename
            expected = (row.get("sha256") or "").strip().lower()
            if not path.is_file() or len(expected) != 64 or sha256_file(path) != expected:
                continue
            candidates[plant_id] = (path, row)
    return candidates


class VolumeDocument(SimpleDocTemplate):
    """Shared book-page document: parchment chrome, running header and outline bookmarks for headings."""

    def __init__(
        self,
        output: Path,
        volume_label: str,
        title: str,
        subject: str,
        *,
        repository_root: Path,
    ):
        output.parent.mkdir(parents=True, exist_ok=True)
        self.repository_root = repository_root
        super().__init__(
            str(output),
            pagesize=design.BOOK_PAGE_SIZE,
            leftMargin=design.MARGIN_X,
            rightMargin=design.MARGIN_X,
            topMargin=design.MARGIN_TOP,
            bottomMargin=design.MARGIN_BOTTOM,
            title=title,
            author="Errington Gardening Encyclopedia Editorial Project",
            subject=subject,
        )
        self._chrome = design.page_chrome(volume_label)
        self._cover_title = title
        self._cover_label = volume_label.split(" — ", 1)[0]
        self._bookmark_count = 0
        self._last_level = -1
        self.page_map: dict[str, dict[str, int | str]] = {}

    def build_volume(self, story: list) -> None:
        def cover(canvas, doc):
            design.draw_book_cover(
                canvas, self._cover_title, design.SERIES_TITLE, self._cover_label
            )

        self.build(story, onFirstPage=cover, onLaterPages=self._chrome)
        map_dir = self.repository_root / "reports" / "publication_page_maps"
        map_dir.mkdir(parents=True, exist_ok=True)
        map_name = Path(self.filename).stem.lower().replace("errington_", "")
        (map_dir / f"{map_name}.json").write_text(
            json.dumps(self.page_map, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
            encoding="utf-8",
        )

    def afterFlowable(self, flowable) -> None:
        level = {"VolH1": 0, "VolH2": 1}.get(
            getattr(flowable, "style", None) and flowable.style.name
        )
        if level is not None:
            level = min(level, self._last_level + 1)
            self._last_level = level
            title = flowable.getPlainText()
            key = getattr(flowable, "_bookmark_key", None) or f"bm{self._bookmark_count}"
            self._bookmark_count += 1
            self.canv.bookmarkPage(key)
            self.canv.addOutlineEntry(title, key, level=level, closed=level > 0)
            self.page_map[key] = {"title": title, "page": self.page}


class MonthRibbon(Flowable):
    def __init__(self, month: str, width: float) -> None:
        super().__init__()
        self.month = month
        self.width = width
        self.height = 22

    def draw(self) -> None:
        month_names = [name.title()[:3] for name in MONTHS]
        cell_width = self.width / len(month_names)
        current = self.month.title()[:3]
        self.canv.saveState()
        self.canv.setFont("Times-Bold", 6.5)
        for index, name in enumerate(month_names):
            x = index * cell_width
            self.canv.setFillColor(design.month_color(name))
            self.canv.setFillAlpha(0.22)
            self.canv.rect(x, 2, cell_width, 14, stroke=0, fill=1)
            self.canv.setFillAlpha(1)
            self.canv.setFillColor(design.INK_COLOR)
            self.canv.drawCentredString(x + cell_width / 2, 6, name)
            if name == current:
                self.canv.setStrokeColor(design.month_color(name))
                self.canv.setLineWidth(1.5)
                self.canv.rect(x + 0.6, 2.6, cell_width - 1.2, 12.8, stroke=1, fill=0)
        self.canv.restoreState()


def publication_styles():
    return design.volume_styles()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def _calendar_mentions(
    plant: dict[str, str],
    entries: list[dict[str, str]],
) -> list[dict[str, str]]:
    aliases = registry_aliases(plant)
    return [entry for entry in entries if aliases & entry_aliases(entry.get("plant_text", ""))]


def _front_matter(story: list, volume: str, title: str, description: str, styles: dict) -> None:
    design.add_volume_front_matter(story, volume, title, description, styles)


def _linked_index_table(
    title: str, rows: list[tuple[str, str, str]], styles: dict, widths: list[float]
) -> list:
    story = [Paragraph(title, styles["h1"])]
    data = [[Paragraph("Entry", styles["cell_head"]), Paragraph("Record", styles["cell_head"])]]
    for label, record_id, anchor in rows:
        data.append(
            [
                Paragraph(f'<link href="#{escape(anchor)}">{escape(label)}</link>', styles["cell"]),
                Paragraph(escape(record_id), styles["cell"]),
            ]
        )
    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), design.ACCENT_COLOR),
                ("GRID", (0, 0), (-1, -1), 0.25, design.GRID_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story.append(table)
    story.append(PageBreak())
    return story


def clean_source_pictograms(text: str) -> str:
    for marker in ("🌍", "🌿", "🌾", "🌸", "❄", "✄", "🍅", "🌲", "💡", "📖", "📌", "🏞", "✓"):
        text = text.replace(marker, " ")
    return " ".join(text.split())


def build_monthly_pdf(base_dir: Path) -> Path:
    entries = read_csv(base_dir / "errington_calendar_entries.csv")
    actions = read_csv(base_dir / "calendar_actions.csv")
    action_labels = {
        "indoor-sowing": "Indoor sowing",
        "direct-sowing": "Direct sowing",
        "transplanting": "Transplanting",
        "succession-sowing": "Succession sowing",
        "harvesting": "Harvesting",
        "flowering": "Flowering",
        "pruning": "Pruning",
        "dividing": "Dividing",
        "propagation": "Propagation",
        "planting": "Planting",
        "frost-risk": "Frost risk",
        "seasonal-maintenance": "Seasonal maintenance",
        "seasonal-observation": "Source observation",
        "unclassified": "Review required",
    }
    action_by_entry = {
        (
            row["month"],
            row["page_number"],
            row["plant_text"],
            row["source_transcription"],
        ): " / ".join(
            action_labels.get(action.strip(), action.strip())
            for action in row["action_types"].split(";")
            if action.strip()
        )
        for row in actions
    }
    output = base_dir / "publications/components/Errington_Monthly_Gardening_Guide.pdf"
    styles = publication_styles()
    cell_style = styles["cell"]
    header_style = styles["cell_head"]
    doc = VolumeDocument(
        output,
        "Volume II — Monthly Gardening Calendar",
        "Errington Monthly Gardening Guide",
        "Unverified source transcription; not a planting recommendation",
        repository_root=base_dir,
    )
    legend_rows = [
        [
            Paragraph(f"<b>{escape(glyph)}</b>", cell_style),
            Paragraph(escape(label), cell_style),
            Paragraph(escape(meaning), cell_style),
        ]
        for glyph, label, meaning in SOURCE_LEGEND
    ]
    legend = Table(
        [
            [
                Paragraph(h, header_style)
                for h in ("Source symbol", "Printed as", "Source legend meaning")
            ]
        ]
        + legend_rows,
        colWidths=[0.95 * inch, 1.3 * inch, 2.65 * inch],
        repeatRows=1,
    )
    legend.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), design.ACCENT_COLOR),
                ("GRID", (0, 0), (-1, -1), 0.25, design.GRID_COLOR),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    story: list = []
    _front_matter(
        story,
        "II",
        "Monthly Gardening Calendar",
        "Source transcription and editorial classifications; not a verified planting calendar.",
        styles,
    )
    story.extend(
        [
            Paragraph("Monthly Gardening Calendar", styles["title"]),
            Paragraph(
                "Working source transcription — not a reviewed planting recommendation. Every row below is "
                "transcribed from the supplied Errington calendar and is <b>unverified</b>; the action label is "
                "an editorial classification, not part of the source.",
                styles["body"],
            ),
            Paragraph("Climate qualification", styles["h2"]),
            Paragraph(
                "The publication baseline is Canadian Plant Hardiness Zone 8a (1991–2020), a provisional planning "
                "baseline. The supplied chart images say 8b; that discrepancy is preserved in the source. "
                "Dates mentioned in the source are approximate planning anchors, not guaranteed frost dates.",
                styles["body"],
            ),
            Paragraph("Source pictograms", styles["h2"]),
            Paragraph(
                "The source rows carry pictograms whose meaning comes from the source's own icon legend. "
                "They are printed here as bracketed labels, for example [Bloom].",
                styles["body"],
            ),
            legend,
            PageBreak(),
        ]
    )
    for month_index, month in enumerate(MONTHS):
        if month_index:
            story.append(PageBreak())
        month_rows = [row for row in entries if row["month"] == month]
        story.append(MonthRibbon(month, doc.width))
        month_style = ParagraphStyle(
            "VolH1",
            parent=styles["h1"],
            textColor=design.month_color(month.title()),
        )
        story.append(Paragraph(month.title(), month_style))
        story.append(
            Paragraph(
                f"{len(month_rows)} source rows. Source categories are shown under each plant name.",
                styles["small"],
            )
        )
        if not month_rows:
            story.append(
                Paragraph(
                    "No documented tasks in the supplied source transcription.", styles["body"]
                )
            )
        else:
            data = [
                [
                    Paragraph(label, header_style)
                    for label in (
                        "Plant and source category",
                        "Source wording (timing and action)",
                        "Action label (editorial)",
                    )
                ]
            ]
            for row in month_rows:
                action_key = (
                    row["month"],
                    row.get("page_number", ""),
                    row["plant_text"],
                    row["row_text"],
                )
                category = f"{row['page_type'].title()} · {row['section'].title()}".replace(
                    "Bc ", "BC "
                )
                data.append(
                    [
                        Paragraph(
                            f"<b>{escape(tokenize(row['plant_text']))}</b><br/><font size=9 color='#7b756c'>"
                            f"{escape(category)}; source p. {escape(row.get('page_number', ''))}</font>",
                            cell_style,
                        ),
                        Paragraph(escape(tokenize(row["row_text"])), cell_style),
                        Paragraph(
                            escape(action_by_entry.get(action_key, "Review required")), cell_style
                        ),
                    ]
                )
            table = Table(data, colWidths=[1.55 * inch, 2.3 * inch, 1.05 * inch], repeatRows=1)
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), design.ACCENT_COLOR),
                        ("GRID", (0, 0), (-1, -1), 0.25, design.GRID_COLOR),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            story.append(table)
    doc.build_volume(story)
    return output


def build_directory_pdf(base_dir: Path) -> Path:
    registry = read_csv(base_dir / "plant_registry.csv")
    profiles = load_practical_profiles(base_dir)
    verifications = {
        row["plant_id"]: row for row in read_csv(base_dir / "plant_verification_register.csv")
    }
    calendar_entries = read_csv(base_dir / "errington_calendar_entries.csv")
    illustrations = load_plant_illustrations(base_dir)
    candidates = load_plant_candidates(base_dir)
    output = base_dir / "publications/components/Errington_Illustrated_Plant_Directory.pdf"
    title = (
        "Errington Illustrated Plant Directory"
        if illustrations
        else (
            "Errington Plant Directory — Review Candidates Included"
            if candidates
            else "Errington Plant Directory — Verified Illustrations Pending"
        )
    )
    styles = publication_styles()
    doc = VolumeDocument(
        output,
        "Volume III — Illustrated Plant Directory",
        title,
        f"Plant directory — {len(illustrations)} approved illustrations; "
        "botanical identities and profiles remain under review",
        repository_root=base_dir,
    )
    story: list = []
    _front_matter(
        story,
        "III",
        "Illustrated Plant Directory",
        "Stable plant records and their current verification and illustration status.",
        styles,
    )
    story.extend(
        [
            Paragraph(title, styles["title"]),
            Paragraph(
                f"{len(illustrations)} of {len(registry)} records have approved illustrations. "
                f"{len(candidates)} hash-verified candidate plates are shown for review; they "
                "are not approved botanical illustrations. Botanical names and profiles remain "
                "unverified unless noted. Practical guidance is drafted from extension search "
                "excerpts; the full sources have not yet been reviewed.",
                styles["body"],
            ),
            Paragraph(
                "AI-researched: drafted using cited sources. AI-reviewed: additionally checked "
                "by AI for consistency and unsupported claims. Owner-reviewed: accepted by the "
                "owner after checking the sources.",
                styles["small"],
            ),
            Spacer(1, 12),
        ]
    )
    story.append(Paragraph("Plant indexes", styles["h1"]))
    story.append(
        Paragraph(
            "Index labels use registry values as recorded; they do not imply that pending taxonomy is accepted.",
            styles["small"],
        )
    )
    anchors = {row["plant_id"]: f"profile-{row['plant_id']}" for row in registry}
    common_rows = [
        (row["display_name"], row["plant_id"], anchors[row["plant_id"]])
        for row in sorted(
            registry, key=lambda item: (item["display_name"].casefold(), item["plant_id"])
        )
    ]
    scientific_rows = [
        (
            f"{row.get('latin_name', '').strip() or 'Scientific name unresolved'} "
            f"({verifications.get(row['plant_id'], {}).get('taxonomy_status', 'unreviewed')})",
            row["plant_id"],
            anchors[row["plant_id"]],
        )
        for row in sorted(
            registry, key=lambda item: (item.get("latin_name", "").casefold(), item["plant_id"])
        )
    ]
    subject_rows = [
        (
            row.get("category", "").strip() or "Unclassified",
            row["plant_id"],
            anchors[row["plant_id"]],
        )
        for row in sorted(
            registry,
            key=lambda item: (item.get("category", "").casefold(), item["display_name"].casefold()),
        )
    ]
    story.extend(
        _linked_index_table("Common-name index", common_rows, styles, [3.15 * inch, 1.75 * inch])
    )
    story.extend(
        _linked_index_table(
            "Recorded scientific-name index", scientific_rows, styles, [3.15 * inch, 1.75 * inch]
        )
    )
    story.append(Paragraph("Subject index — registry categories", styles["h1"]))
    story.append(
        Paragraph(
            "These categories describe the registry's actual grouping; they are not claims of complete topical coverage.",
            styles["small"],
        )
    )
    story.extend(
        _linked_index_table("Registry categories", subject_rows, styles, [3.15 * inch, 1.75 * inch])
    )
    current_letter = ""
    for row in sorted(registry, key=lambda item: item["display_name"].casefold()):
        plant_id = row["plant_id"]
        verification = verifications.get(plant_id, {})
        letter_group = row["display_name"][:1].upper()
        letter_heading = None
        if letter_group != current_letter:
            current_letter = letter_group
            letter_heading = Paragraph(f"{letter_group}", styles["h1"])
        profile_heading = Paragraph(
            escape(row["display_name"]),
            ParagraphStyle(
                "VolH2",
                parent=styles["h2"],
                textColor=design.chapter_color(row.get("category", "") or row["display_name"]),
            ),
        )
        profile_heading._bookmark_key = anchors[plant_id]
        profile_items = [
            profile_heading,
            Paragraph(
                f"Recorded botanical name: {row.get('latin_name', 'unknown')}<br/>"
                f"Family as recorded: {row.get('family', 'unknown')}<br/>"
                f"Taxonomy: {verification.get('taxonomy_status', 'unreviewed')}<br/>"
                f"Cultivar: {verification.get('cultivar_status', 'unreviewed')}<br/>"
                f"Illustration: {verification.get('illustration_status', 'pending-review')}",
                styles["body"],
            ),
        ]
        if letter_heading is not None:
            profile_items.insert(0, letter_heading)
        profile = profiles.get(plant_id)
        if profile:
            profile_items.append(
                Paragraph(
                    f"<b>Profile status:</b> {escape(practical_profile_status(profile))}",
                    styles["body"],
                )
            )
            for label, field in (
                ("Scope", "scope"),
                ("Plant", "plant"),
                ("Care", "care"),
                ("Harvest", "harvest"),
                ("Watch", "watch"),
                ("Errington", "regional"),
            ):
                profile_items.append(
                    Paragraph(f"<b>{label}:</b> {escape(profile[field])}", styles["body"])
                )
            for url in (profile["source_url"], profile.get("additional_source_url", "")):
                if url:
                    profile_items.append(
                        Paragraph(
                            f'<b>Source:</b> <link href="{escape(url)}">{escape(url)}</link>',
                            styles["small"],
                        )
                    )
        mentions = _calendar_mentions(row, calendar_entries)
        profile_items.append(
            Paragraph(
                "Source-calendar mentions — transcription only, not verified timing",
                styles["h2"],
            )
        )
        if mentions:
            mention_rows = [
                [
                    Paragraph("Month / source", styles["cell_head"]),
                    Paragraph("Source wording", styles["cell_head"]),
                ]
            ]
            for entry in mentions[:2]:
                grouped = "/" in entry.get("plant_text", "") or "," in entry.get("plant_text", "")
                source_label = (
                    f"{(entry.get('month') or 'Unresolved').title()} · "
                    f"{(entry.get('section') or 'Unclassified').title()} · source p. "
                    f"{entry.get('page_number') or 'unresolved'}"
                )
                if grouped:
                    source_label += " · grouped entry"
                mention_rows.append(
                    [
                        Paragraph(escape(source_label), styles["cell"]),
                        Paragraph(escape(tokenize(entry.get("row_text", ""))), styles["cell"]),
                    ]
                )
            mention_table = Table(
                mention_rows,
                colWidths=[1.75 * inch, 3.15 * inch],
                repeatRows=1,
                hAlign="LEFT",
            )
            mention_table.setStyle(
                TableStyle(
                    [
                        (
                            "BACKGROUND",
                            (0, 0),
                            (-1, 0),
                            design.chapter_color(row.get("category", "")),
                        ),
                        ("GRID", (0, 0), (-1, -1), 0.25, design.GRID_COLOR),
                        ("BACKGROUND", (0, 1), (-1, -1), colors.HexColor("#faf7ef")),
                        ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ("LEFTPADDING", (0, 0), (-1, -1), 4),
                        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                        ("TOPPADDING", (0, 0), (-1, -1), 3),
                        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                    ]
                )
            )
            profile_items.append(mention_table)
            if len(mentions) > 2:
                additional_mentions = "; ".join(
                    f"{(entry.get('month') or 'Unresolved').title()} p."
                    f"{entry.get('page_number') or 'unresolved'}"
                    f"{' (grouped)' if '/' in entry.get('plant_text', '') or ',' in entry.get('plant_text', '') else ''}"
                    for entry in mentions[2:]
                )
                profile_items.append(
                    Paragraph(
                        f"Additional Volume II source pages: {escape(additional_mentions)}",
                        styles["small"],
                    )
                )
        else:
            profile_items.append(
                Paragraph(
                    "No matching plant-specific source row was found in the current transcription.",
                    styles["small"],
                )
            )
        story.append(KeepTogether(profile_items))
        illustration = illustrations.get(plant_id)
        if illustration:
            reader = ImageReader(str(illustration))
            image_width, image_height = reader.getSize()
            scale = min(2.4 * inch / image_width, 3.6 * inch / image_height)
            image = Image(
                str(illustration),
                width=image_width * scale,
                height=image_height * scale,
            )
            image.hAlign = "CENTER"
            story.extend([Spacer(1, 6), image])
        else:
            candidate = candidates.get(plant_id)
            if candidate:
                candidate_path, candidate_row = candidate
                reader = ImageReader(str(candidate_path))
                image_width, image_height = reader.getSize()
                scale = min(2.4 * inch / image_width, 3.6 * inch / image_height)
                image = Image(
                    str(candidate_path),
                    width=image_width * scale,
                    height=image_height * scale,
                )
                image.hAlign = "CENTER"
                story.extend(
                    [
                        Spacer(1, 6),
                        image,
                        Paragraph(
                            "Candidate generated plate — "
                            f"{escape(candidate_row.get('review_status', 'REVIEW_PENDING'))}; "
                            "not scientifically reviewed, rights-cleared, or approved.",
                            styles["small"],
                        ),
                    ]
                )
            else:
                story.append(
                    Paragraph(
                        "No candidate plate or approved illustration available.",
                        styles["body"],
                    )
                )
        story.append(Spacer(1, 6))
    doc.build_volume(story)
    return output


def build_botanical_collection_pdf(base_dir: Path) -> Path:
    registry = read_csv(base_dir / "plant_registry.csv")
    illustrations = load_plant_illustrations(base_dir)
    candidates = load_plant_candidates(base_dir)
    output = base_dir / "publications/components/Errington_Botanical_Illustration_Collection.pdf"
    styles = publication_styles()
    doc = VolumeDocument(
        output,
        "Volume IV — Botanical Illustration Atlas",
        "Errington Botanical Illustration Review Register",
        f"{len(illustrations)} approved illustrations; unapproved artwork is withheld",
        repository_root=base_dir,
    )
    story = []
    _front_matter(
        story,
        "IV",
        "Botanical Illustration Atlas",
        "Illustration records remain candidates unless a valid human approval record exists.",
        styles,
    )
    story.extend(
        [
            Paragraph("Errington Botanical Illustration Review Register", styles["title"]),
            Paragraph(
                f"{len(illustrations)} approved illustrations for {len(registry)} registry records. "
                f"{len(candidates)} hash-verified candidate plates are included for review only.",
                styles["body"],
            ),
            Paragraph(
                "Candidate plates are not approved botanical images. Do not use one to establish "
                "identity, morphology, range, cultivar, provenance, licensing, or horticultural suitability.",
                styles["small"],
            ),
        ]
    )
    for row in sorted(registry, key=lambda item: item["display_name"].casefold()):
        story.extend(
            [
                PageBreak(),
                Paragraph(escape(row["display_name"]), styles["h1"]),
                Paragraph(
                    f"Stable ID: {row['plant_id']}<br/>"
                    f"Recorded name: {escape(row['latin_name'] or 'Unresolved')}<br/>"
                    f"Family: {escape(row['family'] or 'Unresolved')}",
                    styles["body"],
                ),
            ]
        )
        illustration = illustrations.get(row["plant_id"])
        if illustration:
            reader = ImageReader(str(illustration))
            iw, ih = reader.getSize()
            scale = min(4.6 * inch / iw, 6.0 * inch / ih)
            image = Image(str(illustration), width=iw * scale, height=ih * scale)
            image.hAlign = "CENTER"
            story.extend([Spacer(1, 8), image])
            story.append(Paragraph("Approved botanical illustration.", styles["body"]))
        else:
            candidate = candidates.get(row["plant_id"])
            if candidate:
                candidate_path, candidate_row = candidate
                reader = ImageReader(str(candidate_path))
                iw, ih = reader.getSize()
                scale = min(4.6 * inch / iw, 6.0 * inch / ih)
                image = Image(str(candidate_path), width=iw * scale, height=ih * scale)
                image.hAlign = "CENTER"
                story.extend(
                    [
                        Spacer(1, 8),
                        image,
                        Paragraph(
                            "Candidate generated plate — "
                            f"{escape(candidate_row.get('review_status', 'REVIEW_PENDING'))}; "
                            "not scientifically reviewed, rights-cleared, or approved.",
                            styles["body"],
                        ),
                    ]
                )
            else:
                story.append(
                    Paragraph(
                        "No candidate plate or approved illustration available.",
                        styles["body"],
                    )
                )
    doc.build_volume(story)
    return output


def build_figure_collection_pdf(base_dir: Path) -> Path:
    manifest = base_dir / "educational_figures" / "figure_manifest.csv"
    figures = read_csv(manifest)
    output = base_dir / "publications/components/Errington_Educational_Figure_Collection.pdf"
    styles = publication_styles()
    doc = VolumeDocument(
        output,
        "Volume V — Educational Figures and Diagrams",
        "Errington Educational Figure Collection",
        f"{len(figures)} educational concept figures pending source and human review",
        repository_root=base_dir,
    )
    story = []
    _front_matter(
        story,
        "V",
        "Educational Figures and Diagrams",
        "Educational figure concepts, with artwork withheld pending source verification and review.",
        styles,
    )
    story.extend(
        [
            Paragraph("Errington Educational Figure Collection", styles["title"]),
            Paragraph(
                f"{len(figures)} stable educational figures. Captions and accessibility text are "
                "included, and rendered candidates are shown for review. Source references and "
                "final human review remain pending.",
                styles["body"],
            ),
        ]
    )
    for row in figures:
        story.extend(
            [
                PageBreak(),
                Paragraph(escape(row["title"]), styles["h1"]),
                Paragraph(escape(row["caption"]), styles["body"]),
                Paragraph(
                    "Candidate figure — source and human review pending; not a reviewed teaching diagram.",
                    styles["small"],
                ),
            ]
        )
        image_path = base_dir / "educational_figures" / row["filename"]
        if not image_path.is_file():
            raise FileNotFoundError(f"Figure candidate is missing: {row['filename']}")
        expected = (row.get("sha256") or "").strip().lower()
        if len(expected) != 64 or sha256_file(image_path) != expected:
            raise ValueError(f"Figure candidate hash mismatch: {row['filename']}")
        reader = ImageReader(str(image_path))
        iw, ih = reader.getSize()
        scale = min(4.8 * inch / iw, 3.2 * inch / ih)
        image = Image(str(image_path), width=iw * scale, height=ih * scale)
        image.hAlign = "CENTER"
        story.extend(
            [
                Spacer(1, 4),
                image,
                Paragraph(
                    f"Accessibility text: {escape(row['accessibility_text'])}", styles["small"]
                ),
                Paragraph(
                    f"Figure ID: {escape(row['figure_id'])}; "
                    f"{escape(row['approval_status'])}. "
                    "Candidate only — not scientifically reviewed or approved.",
                    styles["small"],
                ),
            ]
        )
    doc.build_volume(story)
    return output


def build_figure_review_pdf(base_dir: Path) -> Path:
    manifest = base_dir / "educational_figures" / "figure_manifest.csv"
    figures = read_csv(manifest)
    output = base_dir / "publications/review/Errington_Educational_Figure_Review.pdf"
    styles = publication_styles()
    doc = VolumeDocument(
        output,
        "Review supplement — not for publication",
        "Educational Figure Candidate Review",
        "Source-tracked candidate diagrams requiring independent review",
        repository_root=base_dir,
    )
    story = []
    _front_matter(
        story,
        "Review",
        "Educational Figure Candidate Review",
        "A separate working review packet. These candidates are not included in the reader edition.",
        styles,
    )
    for row in figures:
        image_path = base_dir / "educational_figures" / row["filename"]
        if not image_path.is_file():
            raise FileNotFoundError(f"Figure candidate is missing: {image_path.name}")
        source_rows = json.loads(row["source_references"])
        story.extend(
            [
                PageBreak(),
                Paragraph(escape(row["title"]), styles["h1"]),
                Paragraph(escape(row["caption"]), styles["body"]),
            ]
        )
        reader = ImageReader(str(image_path))
        iw, ih = reader.getSize()
        scale = min(4.8 * inch / iw, 3.2 * inch / ih)
        image = Image(str(image_path), width=iw * scale, height=ih * scale)
        image.hAlign = "CENTER"
        story.extend(
            [
                Spacer(1, 4),
                image,
                Paragraph(
                    f"Accessibility text: {escape(row['accessibility_text'])}",
                    styles["small"],
                ),
                Paragraph(
                    f"Figure ID: {escape(row['figure_id'])}; "
                    f"status: {escape(row['approval_status'])}. "
                    "Candidate only — not scientifically reviewed or approved.",
                    styles["small"],
                ),
                Paragraph(
                    "Source references (search results only; page-level review pending):",
                    styles["h2"],
                ),
            ]
        )
        for source in source_rows:
            title = escape(source["title"])
            url = escape(source["url"], {'"': "&quot;"})
            claim = escape(source["claim"])
            review_status = escape(source["review_status"])
            story.append(
                Paragraph(
                    f'<link href="{url}">{title}</link> ({review_status})<br/>{claim}',
                    styles["small"],
                )
            )
        story.append(
            Paragraph(
                "Review against the cited source text, check labels and relationships, "
                "record the reviewer and decision, and bind any approval to this image hash.",
                styles["small"],
            )
        )
    doc.build_volume(story)
    return output


def main() -> None:
    from gardening.validation.data_model import validate_authoritative_registry

    validate_authoritative_registry(BASE_DIR)
    print(build_monthly_pdf(BASE_DIR).name)
    print(build_directory_pdf(BASE_DIR).name)
    print(build_botanical_collection_pdf(BASE_DIR).name)
    print(build_figure_collection_pdf(BASE_DIR).name)
    print(build_figure_review_pdf(BASE_DIR).name)
    print(build_combined_pdf(BASE_DIR).name)


if __name__ == "__main__":
    main()
