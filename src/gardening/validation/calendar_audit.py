"""Layered, non-destructive audit of the 359 transcribed calendar entries.

Layer 1 is the verbatim transcription (never edited). Layer 2 decodes symbols using the source
calendar's own legend and splits grouped plant names into members; it is mechanical, not a horticultural
review. Layers 3 (independently verified recommendation) and 4 (Errington-specific recommendation) stay
NOT_VERIFIED / NOT_ESTABLISHED until sourced evidence and a named reviewer exist. Flags are candidates for
human review; none is a correction.
"""
from __future__ import annotations

import csv
import re
from collections import Counter
from pathlib import Path

from gardening.validation.plan_reconciliation import normalise

OUT_DIR = Path("reports") / "calendar_audit"
SOURCE_ID = "ERRINGTON-CALENDAR-PDF"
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
    "entry_id", "source_id", "page_number", "month", "page_type", "section", "plant_text", "row_text",
    "indoor_sow", "direct_sow_or_transplant", "harvest_bloom_action", "symbols_decoded", "grouped_row",
    "member_count", "registry_plant_id", "mechanical_flags", "layer2_reviewed_interpretation",
    "layer3_verified_recommendation", "layer4_errington_recommendation", "reviewer", "review_date",
)
MEMBER_FIELDS = ("entry_id", "month", "section", "member_text", "registry_candidates", "status")


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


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
                    flags.append(f"symbol-column-mismatch: {symbol} in {column} (check against the source page image)")
        if "❄" in entry["row_text"] and entry["month"] not in FROST_MONTHS:
            flags.append("frost-marker-outside-source-frost-months")
        symbols = sorted({s for s in LEGEND if s in entry["row_text"]})
        layers.append({
            "entry_id": entry_id, "source_id": SOURCE_ID, "page_number": entry["page_number"], "month": entry["month"],
            "page_type": entry["page_type"], "section": entry["section"], "plant_text": entry["plant_text"],
            "row_text": entry["row_text"], "indoor_sow": entry["indoor_sow"],
            "direct_sow_or_transplant": entry["direct_sow_or_transplant"],
            "harvest_bloom_action": entry["harvest_bloom_action"],
            "symbols_decoded": "; ".join(f"{s}={LEGEND[s]}" for s in symbols),
            "grouped_row": str(grouped).lower(), "member_count": str(len(parts)) if grouped else "1",
            "registry_plant_id": action["plant_id"], "mechanical_flags": " | ".join(flags),
            "layer2_reviewed_interpretation": "UNREVIEWED",
            "layer3_verified_recommendation": "NOT_VERIFIED",
            "layer4_errington_recommendation": "NOT_ESTABLISHED",
            "reviewer": "", "review_date": "",
        })
        for part in parts:
            hits = sorted(index.get(normalise(part), set()))
            member_rows.append({
                "entry_id": entry_id, "month": entry["month"], "section": entry["section"], "member_text": part,
                "registry_candidates": "|".join(hits),
                "status": "member of a grouped source row; not an individual recommendation; unreviewed",
            })
    flag_counts = Counter(f.split(":")[0] for row in layers for f in row["mechanical_flags"].split(" | ") if f)
    return {"layers": layers, "members": member_rows, "summary": {
        "entries": len(layers), "months": len({r["month"] for r in layers}),
        "grouped_rows": sum(r["grouped_row"] == "true" for r in layers), "members": len(member_rows),
        "members_without_registry_match": sum(not m["registry_candidates"] for m in member_rows),
        "flag_counts": dict(sorted(flag_counts.items())),
        "entries_with_any_flag": sum(bool(r["mechanical_flags"]) for r in layers),
        "reviewed": 0, "verified": 0}}


def _markdown(summary: dict) -> str:
    flags = "\n".join(f"| {k} | {v} |" for k, v in summary["flag_counts"].items())
    return f"""# Calendar audit (mechanical layer)

Status: `IN_PROGRESS`. This is not a horticultural review. The verbatim transcription in
`errington_calendar_entries.csv` is unchanged and `SOURCE_SHA256SUMS.txt` still covers it.

| Measure | Value |
|---|---:|
| Entries audited | {summary['entries']} |
| Months | {summary['months']} |
| Grouped source rows | {summary['grouped_rows']} |
| Individual members listed from grouped rows | {summary['members']} |
| Members with no registry match | {summary['members_without_registry_match']} |
| Entries with at least one flag | {summary['entries_with_any_flag']} |
| Entries human-reviewed | {summary['reviewed']} |
| Entries independently verified | {summary['verified']} |

## Flags (candidates for human review, not corrections)

| Flag | Count |
|---|---:|
{flags}

## Layers

1. Verbatim transcription: unchanged.
2. Symbols decoded with the source calendar's own legend; grouped rows split into members. A member is not an
   individual recommendation.
3. Independently verified recommendation: `NOT_VERIFIED` for every entry.
4. Errington-specific recommendation: `NOT_ESTABLISHED` for every entry.

## Open source ambiguities

- The legend uses 🌍 for indoor sowing and inside the transplant pair 🌍→🌍, so a lone 🌍 is ambiguous.
- Zone 8a (calendar PDF) versus 8b (both chart images) and the April 15 / October 15 frost anchors are
  unresolved; see `docs/CLIMATE_EVIDENCE.md`.
- Symbol-column mismatches may be transcription column-parsing errors or genuine source layout; each needs a check
  against the source page image.
"""


def write(root: Path) -> dict:
    result = audit(root)
    out = root / OUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    for name, fields, rows in (("CALENDAR_LAYERS.csv", LAYER_FIELDS, result["layers"]),
                               ("CALENDAR_GROUPED_MEMBERS.csv", MEMBER_FIELDS, result["members"])):
        with (out / name).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    (out / "CALENDAR_AUDIT.md").write_text(_markdown(result["summary"]), encoding="utf-8")
    return result["summary"]
