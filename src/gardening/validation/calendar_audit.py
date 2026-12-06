"""Layered, non-destructive audit of the 359 transcribed calendar entries.

Layer 1 is the verbatim transcription (never edited). Layer 2 decodes symbols using the source
calendar's own legend and splits grouped plant names into members; it is mechanical, not a horticultural
review. Layers 3 (independently verified recommendation) and 4 (Errington-specific recommendation) stay
NOT_VERIFIED / NOT_ESTABLISHED until sourced evidence and a named reviewer exist. Flags are candidates for
human review; none is a correction.
"""

from __future__ import annotations

import csv
import hashlib
import json
import re
import unicodedata
from collections import Counter
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from pypdf import PdfReader

from gardening.validation.plan_reconciliation import normalise

OUT_DIR = Path("reports") / "calendar_audit"
SOURCE_ID = "ERRINGTON-CALENDAR-PDF"
SOURCE_PDF = "Errington BC Zone 8a Planting Calendar.pdf"
SOURCE_TEXT_FIELDS = (
    "entry_id",
    "page_number",
    "source_pdf",
    "source_pdf_sha256",
    "page_text_sha256",
    "text_layer_status",
    "comparison_method",
    "review_note",
)
LEGEND = {  # copied from the source calendar's "Full Icon Legend" (ERRINGTON_CALENDAR_FULL_TEXT.md)
    "🌍": "indoor sow (also appears inside the transplant pair 🌍→🌍)",
    "🌿": "direct sow outdoors",
    "🌾": "harvest",
    "🌸": "bloom",
    "❄": "frost risk",
    "✄": "prune / deadhead",
    "🍅": "plant bulb / tuber",
    "🌲": "overwinter / mulch",
}
EXPECTED = {
    "indoor_sow": set("🌍"),
    "direct_sow_or_transplant": set("🌿🌍🍅"),
    "harvest_bloom_action": set("🌾🌸❄✄🌲"),
}
FROST_MONTHS = {"OCTOBER", "NOVEMBER", "DECEMBER", "JANUARY", "FEBRUARY", "MARCH", "APRIL"}
_SPLIT = re.compile(r"\s*/\s*|\s*,\s*(?![^()]*\))|\s+&\s+|\s+and\s+", re.I)
LAYER_FIELDS = (
    "entry_id",
    "source_id",
    "page_number",
    "month",
    "page_type",
    "section",
    "plant_text",
    "row_text",
    "indoor_sow",
    "direct_sow_or_transplant",
    "harvest_bloom_action",
    "symbols_decoded",
    "grouped_row",
    "member_count",
    "registry_plant_id",
    "mechanical_flags",
    "layer2_reviewed_interpretation",
    "layer3_verified_recommendation",
    "layer4_errington_recommendation",
    "reviewer",
    "review_date",
)
MEMBER_FIELDS = ("entry_id", "month", "section", "member_text", "registry_candidates", "status")
RECONSTRUCTED_FIELDS = (
    "section",
    "plant_text",
    "plant_normalized",
    "indoor_sow",
    "direct_sow_or_transplant",
    "harvest_bloom_action",
)
REVIEW_FIELDS = (
    "calendar_entry_id",
    "source_id",
    "original_text",
    "original_page_or_section",
    "original_symbol_or_marker",
    "plant_ids",
    "plant_identity_status",
    "action_type",
    "recommended_month",
    "recommended_date_start",
    "recommended_date_end",
    "recommended_conditions",
    "source_claims",
    "source_urls",
    "source_passages_or_sections",
    "source_access_status",
    "regional_applicability",
    "errington_applicability",
    "weather_dependency",
    "soil_dependency",
    "reviewer_status",
    "reviewer_identity",
    "reviewer_qualification",
    "review_date",
    "decision",
    "decision_rationale",
    "publication_status",
)


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _normalise_source_text(text: str) -> str:
    text = unicodedata.normalize("NFKC", text).casefold()
    text = re.sub(r"[\u2010-\u2015\u2212]", "-", text)
    return " ".join(text.split())


def source_text_audit(root: Path) -> dict:
    entries = _read(root / "errington_calendar_entries.csv")
    source_path = root / SOURCE_PDF
    source_hash = hashlib.sha256(source_path.read_bytes()).hexdigest()
    reader = PdfReader(source_path)
    rows = []
    page_texts: dict[int, str] = {}
    for number, entry in enumerate(entries, 1):
        page_number = int(entry["page_number"])
        if page_number < 1 or page_number > len(reader.pages):
            raise ValueError(f"Calendar entry {number} references missing PDF page {page_number}.")
        if page_number not in page_texts:
            page_texts[page_number] = reader.pages[page_number - 1].extract_text() or ""
        page_text = page_texts[page_number]
        row_text = _normalise_source_text(entry["row_text"])
        matches = bool(row_text and row_text in _normalise_source_text(page_text))
        rows.append(
            {
                "entry_id": f"CAL-{number:04d}",
                "page_number": str(page_number),
                "source_pdf": SOURCE_PDF,
                "source_pdf_sha256": source_hash,
                "page_text_sha256": hashlib.sha256(page_text.encode("utf-8")).hexdigest(),
                "text_layer_status": "MATCHED" if matches else "REQUIRES_PAGE_REVIEW",
                "comparison_method": "case-insensitive NFKC text; normalized dashes and whitespace; substring",
                "review_note": (
                    ""
                    if matches
                    else "The full transcription row was not found verbatim in the PDF text layer; inspect the page image."
                ),
            }
        )
    return {
        "rows": rows,
        "summary": {
            "entries": len(rows),
            "matched": sum(row["text_layer_status"] == "MATCHED" for row in rows),
            "requires_page_review": sum(
                row["text_layer_status"] == "REQUIRES_PAGE_REVIEW" for row in rows
            ),
            "source_pdf_sha256": source_hash,
        },
    }


def reconstruct_transcriptions(root: Path) -> list[dict[str, str]]:
    """Apply image-checked corrections to a separate view, never to the source records."""
    entries = _read(root / "errington_calendar_entries.csv")
    if not entries:
        raise ValueError("Calendar source transcription contains no entries")
    corrections = json.loads(
        (root / "data/calendar_transcription_corrections.json").read_text(encoding="utf-8")
    )
    if corrections["source_pdf"] != SOURCE_PDF:
        raise ValueError("Transcription corrections refer to a different source PDF")
    source_hash = hashlib.sha256((root / SOURCE_PDF).read_bytes()).hexdigest()
    if source_hash != corrections["source_pdf_sha256"]:
        raise ValueError("Transcription corrections do not match the source PDF SHA-256")
    if corrections["review_status"] != "AI_PRELIMINARY_IMAGE_CHECK":
        raise ValueError("Unsupported transcription correction review status")

    amendments = {}
    for correction in corrections["corrections"]:
        entry_id = correction["entry_id"]
        if entry_id in amendments:
            raise ValueError(f"Duplicate transcription correction: {entry_id}")
        amendments[entry_id] = correction
    expected_ids = {f"CAL-{number:04d}" for number in range(1, len(entries) + 1)}
    unknown = set(amendments) - expected_ids
    if unknown:
        raise ValueError(f"Unknown transcription correction IDs: {', '.join(sorted(unknown))}")

    rows = []
    for number, entry in enumerate(entries, 1):
        entry_id = f"CAL-{number:04d}"
        corrected = {field: entry[field] for field in RECONSTRUCTED_FIELDS}
        correction = amendments.get(entry_id)
        if correction:
            if (
                correction["page_number"] != entry["page_number"]
                or correction["original_row_text"] != entry["row_text"]
            ):
                raise ValueError(f"{entry_id}: correction does not match the original row")
            changes = correction["changes"]
            if not changes or not correction["reason"].strip():
                raise ValueError(f"{entry_id}: correction requires changes and a reason")
            for field, change in changes.items():
                if field not in RECONSTRUCTED_FIELDS or corrected[field] != change["from"]:
                    raise ValueError(
                        f"{entry_id}: correction field or original value mismatch: {field}"
                    )
                if not isinstance(change["to"], str) or change["to"] == change["from"]:
                    raise ValueError(f"{entry_id}: invalid replacement for {field}")
                corrected[field] = change["to"]
        rows.append(
            {
                "entry_id": entry_id,
                "source_pdf": SOURCE_PDF,
                "source_pdf_sha256": source_hash,
                "page_number": entry["page_number"],
                "month": entry["month"],
                "original_row_text": entry["row_text"],
                **{f"original_{field}": entry[field] for field in RECONSTRUCTED_FIELDS},
                **{f"reconstructed_{field}": corrected[field] for field in RECONSTRUCTED_FIELDS},
                "transcription_status": (
                    corrections["review_status"] if correction else "NOT_IMAGE_REVIEWED"
                ),
                "correction_reason": correction["reason"] if correction else "",
                "horticultural_status": "NOT_ASSESSED_BY_RECONSTRUCTION",
            }
        )
    return rows


def write_reconstructed_transcriptions(root: Path) -> dict[str, int]:
    rows = reconstruct_transcriptions(root)
    out = root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    with (out / "CALENDAR_RECONSTRUCTED_TRANSCRIPTIONS.csv").open(
        "w", newline="", encoding="utf-8"
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return {
        "entries": len(rows),
        "preliminary_corrections": sum(
            row["transcription_status"] == "AI_PRELIMINARY_IMAGE_CHECK" for row in rows
        ),
    }


def members(plant_text: str) -> list[str]:
    base = re.sub(r"\([^)]*\)", "", plant_text)
    return [m.strip() for m in _SPLIT.split(base) if m.strip()]


def _registry_index(registry: list[dict[str, str]]) -> dict[str, set[str]]:
    index: dict[str, set[str]] = {}
    for row in registry:
        for field in ("display_name", "source_name", "normalized_name", "latin_name"):
            key = normalise(row.get(field, ""))
            if key:
                index.setdefault(key, set()).add(row["plant_id"])
    return index


def audit(root: Path) -> dict:
    entries = _read(root / "errington_calendar_entries.csv")
    actions = _read(root / "calendar_actions.csv")
    registry = _read(root / "plant_registry.csv")
    if len(entries) != len(actions):
        raise ValueError("calendar entries and calendar actions differ in length")
    index = _registry_index(registry)
    keys = Counter((e["month"], e["section"], e["plant_normalized"]) for e in entries)
    sections = {}
    for e in entries:
        sections.setdefault((e["month"], e["plant_normalized"]), set()).add(e["section"])
    layers, member_rows = [], []
    for number, (entry, action) in enumerate(zip(entries, actions), 1):
        if (entry["month"], entry["plant_text"]) != (action["month"], action["plant_text"]):
            raise ValueError(f"entry {number} is not aligned with calendar_actions.csv")
        entry_id = f"CAL-{number:04d}"
        grouped = action["grouped_plant_text"].lower() == "true"
        parts = members(entry["plant_text"]) if grouped else []
        flags = []
        if grouped:
            flags.append("grouped-row: members are not individual recommendations")
        if keys[(entry["month"], entry["section"], entry["plant_normalized"])] > 1:
            flags.append("possible-duplicate: same month, section and plant name")
        if len(sections[(entry["month"], entry["plant_normalized"])]) > 1:
            flags.append("same-name-in-multiple-sections: check whether the entries conflict")
        if not any(entry[c] for c in EXPECTED):
            flags.append("no-column-content: no action recorded in any column")
        for column, allowed in EXPECTED.items():
            for symbol in LEGEND:
                if symbol in entry[column] and symbol not in allowed:
                    flags.append(
                        f"symbol-column-mismatch: {symbol} in {column} (check against the source page image)"
                    )
        if "❄" in entry["row_text"] and entry["month"] not in FROST_MONTHS:
            flags.append("frost-marker-outside-source-frost-months")
        symbols = sorted({s for s in LEGEND if s in entry["row_text"]})
        layers.append(
            {
                "entry_id": entry_id,
                "source_id": SOURCE_ID,
                "page_number": entry["page_number"],
                "month": entry["month"],
                "page_type": entry["page_type"],
                "section": entry["section"],
                "plant_text": entry["plant_text"],
                "row_text": entry["row_text"],
                "indoor_sow": entry["indoor_sow"],
                "direct_sow_or_transplant": entry["direct_sow_or_transplant"],
                "harvest_bloom_action": entry["harvest_bloom_action"],
                "symbols_decoded": "; ".join(f"{s}={LEGEND[s]}" for s in symbols),
                "grouped_row": str(grouped).lower(),
                "member_count": str(len(parts)) if grouped else "1",
                "registry_plant_id": action["plant_id"],
                "mechanical_flags": " | ".join(flags),
                "layer2_reviewed_interpretation": "UNREVIEWED",
                "layer3_verified_recommendation": "NOT_VERIFIED",
                "layer4_errington_recommendation": "NOT_ESTABLISHED",
                "reviewer": "",
                "review_date": "",
            }
        )
        for part in parts:
            hits = sorted(index.get(normalise(part), set()))
            member_rows.append(
                {
                    "entry_id": entry_id,
                    "month": entry["month"],
                    "section": entry["section"],
                    "member_text": part,
                    "registry_candidates": "|".join(hits),
                    "status": "member of a grouped source row; not an individual recommendation; unreviewed",
                }
            )
    flag_counts = Counter(
        f.split(":")[0] for row in layers for f in row["mechanical_flags"].split(" | ") if f
    )
    review_rows = _build_review_register(entries, actions)
    return {
        "layers": layers,
        "members": member_rows,
        "summary": {
            "entries": len(layers),
            "months": len({r["month"] for r in layers}),
            "grouped_rows": sum(r["grouped_row"] == "true" for r in layers),
            "members": len(member_rows),
            "members_without_registry_match": sum(
                not m["registry_candidates"] for m in member_rows
            ),
            "flag_counts": dict(sorted(flag_counts.items())),
            "entries_with_any_flag": sum(bool(r["mechanical_flags"]) for r in layers),
            "reviewed": 0,
            "verified": 0,
        },
        "review_register": review_rows,
    }


def _build_review_register(
    entries: list[dict[str, str]], actions: list[dict[str, str]]
) -> list[dict[str, str]]:
    rows = []
    for number, (entry, action) in enumerate(zip(entries, actions), 1):
        grouped = action["grouped_plant_text"].lower() == "true"
        plant_id = action["plant_id"].strip()
        symbols = sorted({symbol for symbol in LEGEND if symbol in entry["row_text"]})
        rows.append(
            {
                "calendar_entry_id": f"CAL-{number:04d}",
                "source_id": SOURCE_ID,
                "original_text": entry["row_text"],
                "original_page_or_section": f"page {entry['page_number']}; {entry['month']}; {entry['section']}",
                "original_symbol_or_marker": " ".join(symbols),
                "plant_ids": plant_id,
                "plant_identity_status": (
                    "GROUPED_UNRESOLVED"
                    if grouped
                    else "CANDIDATE_UNVERIFIED"
                    if plant_id
                    else "UNRESOLVED"
                ),
                "action_type": action["action_types"],
                "recommended_month": entry["month"],
                "recommended_date_start": "",
                "recommended_date_end": "",
                "recommended_conditions": "",
                "source_claims": "",
                "source_urls": "",
                "source_passages_or_sections": "",
                "source_access_status": "TRANSCRIPTION_ONLY",
                "regional_applicability": "NOT_ASSESSED",
                "errington_applicability": "NOT_ASSESSED",
                "weather_dependency": "NOT_ASSESSED",
                "soil_dependency": "NOT_ASSESSED",
                "reviewer_status": "PENDING",
                "reviewer_identity": "",
                "reviewer_qualification": "",
                "review_date": "",
                "decision": "UNRESOLVED",
                "decision_rationale": "No claim-level source review and independent local assessment are recorded.",
                "publication_status": "WITHHELD_UNVERIFIED",
            }
        )
    return rows


def validate_review_register(root: Path) -> dict:
    path = root / OUT_DIR / "CALENDAR_REVIEW_REGISTER.csv"
    if not path.is_file():
        return {
            "errors": [f"Missing calendar review register: {path.relative_to(root)}"],
            "summary": {
                "entries": 0,
                "verified": 0,
                "corrected": 0,
                "rejected": 0,
                "unresolved": 0,
                "approved_for_publication": 0,
                "ready": False,
            },
        }
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        missing_fields = sorted(set(REVIEW_FIELDS) - set(reader.fieldnames or ()))
        rows = list(reader)
    errors = [f"Missing required field: {field}" for field in missing_fields]
    ids = [row.get("calendar_entry_id", "").strip() for row in rows]
    errors.extend(
        f"Duplicate calendar_entry_id: {entry_id}"
        for entry_id, count in sorted(Counter(ids).items())
        if entry_id and count > 1
    )
    expected = audit(root)["review_register"]
    expected_by_id = {row["calendar_entry_id"]: row for row in expected}
    actual_by_id = {row.get("calendar_entry_id", "").strip(): row for row in rows}
    for missing_id in sorted(set(expected_by_id) - set(actual_by_id)):
        errors.append(f"Missing review record: {missing_id}")
    for unexpected_id in sorted(set(actual_by_id) - set(expected_by_id)):
        errors.append(f"Unknown calendar entry ID: {unexpected_id}")

    approved_decisions = {"VERIFIED", "CORRECTED", "APPROVED"}
    published_states = {"APPROVED", "PUBLISHED"}
    immutable_source_fields = (
        "source_id",
        "original_text",
        "original_page_or_section",
        "original_symbol_or_marker",
        "recommended_month",
    )
    missing_sources = 0
    missing_plant_identity = 0
    unsupported_claims = 0
    incomplete_reviews = 0
    for entry_id, row in actual_by_id.items():
        if entry_id not in expected_by_id:
            continue
        for field in immutable_source_fields:
            if row.get(field, "") != expected_by_id[entry_id][field]:
                errors.append(f"{entry_id}: {field} differs from source record")
        for field in ("recommended_date_start", "recommended_date_end", "review_date"):
            value = row.get(field, "").strip()
            if value:
                try:
                    parsed = date.fromisoformat(value)
                except ValueError:
                    errors.append(f"{entry_id}: {field} must be a valid ISO date")
                    continue
                if parsed.isoformat() != value:
                    errors.append(f"{entry_id}: {field} must use YYYY-MM-DD")
        start = row.get("recommended_date_start", "").strip()
        end = row.get("recommended_date_end", "").strip()
        if start and end:
            try:
                if date.fromisoformat(start) > date.fromisoformat(end):
                    errors.append(f"{entry_id}: recommended date range starts after it ends")
            except ValueError:
                pass
        decision = row.get("decision", "").strip().upper()
        publication = row.get("publication_status", "").strip().upper()
        has_sources = bool(
            row.get("source_urls", "").strip()
            and row.get("source_passages_or_sections", "").strip()
            and row.get("source_access_status", "").strip().upper() == "CONTENT_REVIEWED"
        )
        if not has_sources and decision != "REJECTED":
            missing_sources += 1
        if (
            row.get("plant_identity_status", "").strip().upper() != "VERIFIED"
            and decision != "REJECTED"
        ):
            missing_plant_identity += 1
        if row.get("source_claims", "").strip() and not has_sources:
            unsupported_claims += 1
        urls = [url.strip() for url in row.get("source_urls", "").split(";") if url.strip()]
        for url in urls:
            parsed_url = urlsplit(url)
            if parsed_url.scheme != "https" or not parsed_url.netloc:
                errors.append(f"{entry_id}: source URLs must use a valid https URL")
        if row.get("reviewer_status", "").strip().upper() != "REVIEWED" or decision in {
            "",
            "UNRESOLVED",
        }:
            incomplete_reviews += 1
        if decision in approved_decisions or publication in published_states:
            if (
                not row.get("plant_ids", "").strip()
                or row.get("plant_identity_status", "").upper() != "VERIFIED"
            ):
                errors.append(f"{entry_id}: publication requires verified plant identity")
            if not row.get("source_claims", "").strip():
                errors.append(f"{entry_id}: publication requires explicit source-supported claims")
            if (
                not row.get("source_urls", "").strip()
                or not row.get("source_passages_or_sections", "").strip()
            ):
                errors.append(f"{entry_id}: publication requires source URLs and reviewed passages")
            if row.get("source_access_status", "").upper() != "CONTENT_REVIEWED":
                errors.append(f"{entry_id}: cited source content has not been reviewed")
            if row.get("reviewer_status", "").upper() != "REVIEWED":
                errors.append(f"{entry_id}: publication requires completed review")
            if (
                not row.get("reviewer_identity", "").strip()
                or not row.get("review_date", "").strip()
            ):
                errors.append(f"{entry_id}: publication requires reviewer identity and date")
            if not row.get("reviewer_qualification", "").strip():
                errors.append(f"{entry_id}: publication requires reviewer qualification")
            if row.get("regional_applicability", "").upper() not in {"SUPPORTED", "CONDITIONAL"}:
                errors.append(f"{entry_id}: regional applicability is not established")
            if row.get("errington_applicability", "").upper() not in {"SUPPORTED", "CONDITIONAL"}:
                errors.append(f"{entry_id}: Errington applicability is not established")
            if not row.get("recommended_conditions", "").strip() and not (
                row.get("recommended_date_start", "").strip()
                and row.get("recommended_date_end", "").strip()
            ):
                errors.append(f"{entry_id}: publication requires a date window or conditions")
            if row.get("weather_dependency", "").upper() == "NOT_ASSESSED":
                errors.append(f"{entry_id}: weather dependency has not been assessed")
            if row.get("soil_dependency", "").upper() == "NOT_ASSESSED":
                errors.append(f"{entry_id}: soil dependency has not been assessed")
        if publication in published_states and decision not in approved_decisions:
            errors.append(f"{entry_id}: published status conflicts with unresolved decision")
        if row.get("reviewer_status", "").upper() == "REVIEWED":
            if (
                not row.get("reviewer_identity", "").strip()
                or not row.get("review_date", "").strip()
            ):
                errors.append(f"{entry_id}: reviewed status requires reviewer identity and date")

    decisions = [row.get("decision", "").strip().upper() for row in rows]
    counts = Counter(decisions)
    completed_decisions = {"VERIFIED", "CORRECTED", "REJECTED", "APPROVED"}
    approved_count = sum(
        row.get("publication_status", "").strip().upper() in published_states for row in rows
    )
    summary = {
        "entries": len(rows),
        "verified": counts["VERIFIED"],
        "corrected": counts["CORRECTED"],
        "rejected": counts["REJECTED"],
        "unresolved": sum(decision not in completed_decisions for decision in decisions),
        "approved_for_publication": approved_count,
        "missing_source_evidence": missing_sources,
        "missing_plant_identity": missing_plant_identity,
        "unsupported_claims": unsupported_claims,
        "incomplete_reviews": incomplete_reviews,
        "ready": not errors and len(rows) == len(expected) and approved_count == len(expected),
    }
    return {"errors": errors, "summary": summary}


def _markdown(summary: dict) -> str:
    flags = "\n".join(f"| {k} | {v} |" for k, v in summary["flag_counts"].items())
    return f"""# Calendar audit (mechanical layer)

Status: `IN_PROGRESS`. This is not a horticultural review. The verbatim transcription in
`errington_calendar_entries.csv` is unchanged and `SOURCE_SHA256SUMS.txt` still covers it.

| Measure | Value |
|---|---:|
| Entries audited | {summary["entries"]} |
| Months | {summary["months"]} |
| Grouped source rows | {summary["grouped_rows"]} |
| Individual members listed from grouped rows | {summary["members"]} |
| Members with no registry match | {summary["members_without_registry_match"]} |
| Entries with at least one flag | {summary["entries_with_any_flag"]} |
| Entries human-reviewed by this mechanical audit | {summary["reviewed"]} |
| Entries independently verified by this mechanical audit | {summary["verified"]} |

## Flags (candidates for human review, not corrections)

| Flag | Count |
|---|---:|
{flags}

## Layers

1. Verbatim transcription: unchanged.
2. Symbols decoded with the source calendar's own legend; grouped rows split into members. A member is not an
   individual recommendation.
3. This mechanical audit does not determine independently verified recommendations.
4. This mechanical audit does not establish Errington-specific recommendations.

The per-entry evidence and decision fields are in `CALENDAR_REVIEW_REGISTER.csv`. Missing source review,
unresolved plant identity, unsupported claims, and incomplete reviewer states remain explicit; they are not
treated as passed checks. This file is created only when absent and is not reset when the audit is rerun.

## Open source ambiguities

- The legend uses 🌍 for indoor sowing and inside the transplant pair 🌍→🌍, so a lone 🌍 is ambiguous.
- The original calendar and chart conflict on hardiness-zone labels, and its April 15 / October 15 frost anchors
  are not verified safe dates; see `docs/CLIMATE_EVIDENCE.md` and `docs/CLIMATE_PUBLICATION_DECISIONS.md`.
- Symbol-column mismatches may be transcription column-parsing errors or genuine source layout; each needs a check
  against the source page image.
"""


def write(root: Path) -> dict:
    result = audit(root)
    out = root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    for name, fields, rows in (
        ("CALENDAR_LAYERS.csv", LAYER_FIELDS, result["layers"]),
        ("CALENDAR_GROUPED_MEMBERS.csv", MEMBER_FIELDS, result["members"]),
    ):
        with (out / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    review_path = out / "CALENDAR_REVIEW_REGISTER.csv"
    try:
        with review_path.open("x", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=REVIEW_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(result["review_register"])
    except FileExistsError:
        pass
    (out / "CALENDAR_AUDIT.md").write_text(_markdown(result["summary"]), encoding="utf-8")
    return result["summary"]


def write_source_text_audit(root: Path) -> dict:
    result = source_text_audit(root)
    out = root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    with (out / "CALENDAR_SOURCE_TEXT_CHECK.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=SOURCE_TEXT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(result["rows"])
    return result["summary"]
