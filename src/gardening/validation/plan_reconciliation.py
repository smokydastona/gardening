"""Reconcile the 125-entry historical master plan with the 137-record registry.

Purely mechanical: names are matched after normalisation against registry display, source,
normalised and Latin names. Nothing is added to or removed from the registry. Every entry that
is not an exact normalised match is reported for a person to resolve; no synonym or cultivar
relationship is asserted here.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

PLAN = "ERRINGTON_MASTER_PLAN.md"
REGISTRY = "plant_registry.csv"
OUT_CSV = "reports/PLAN_REGISTRY_RECONCILIATION.csv"
OUT_MD = "reports/PLAN_REGISTRY_RECONCILIATION.md"
SECTION = re.compile(r"^### (.+?) \((\d+)\)\s*$")
ITEM = re.compile(r"^\d+\.\s+(.+?)\.?\s*$")
STOP = re.compile(r"^### Total Plants Requiring Full Entries: (\d+)")


def normalise(name: str) -> str:
    text = re.sub(r"[^a-z0-9 ]+", " ", name.lower())
    words = [w for w in text.split() if w not in {"the", "and"}]
    singular = []
    for word in words:
        if word.endswith("ies") and len(word) > 4:
            word = word[:-3] + "y"
        elif word.endswith("oes") and len(word) > 4:
            word = word[:-2]
        elif word.endswith("s") and not word.endswith(("ss", "us")) and len(word) > 3:
            word = word[:-1]
        singular.append(word)
    return " ".join(singular)


def plan_entries(repo: Path) -> tuple[list[dict], int]:
    entries: list[dict] = []
    section, declared, stated_total = "", 0, 0
    in_list = False
    for line in (repo / PLAN).read_text(encoding="utf-8").splitlines():
        if line.startswith("## 5. Master Plant List"):
            in_list = True
            continue
        if not in_list:
            continue
        stop = STOP.match(line)
        if stop:
            stated_total = int(stop.group(1))
            break
        head = SECTION.match(line)
        if head:
            section, declared = head.group(1), int(head.group(2))
            continue
        item = ITEM.match(line)
        if item and section:
            entries.append({"section": section, "declared": declared, "name": item.group(1)})
    return entries, stated_total


def reconcile(repo: Path, write: bool = True) -> dict:
    registry = list(csv.DictReader((repo / REGISTRY).open(newline="", encoding="utf-8")))
    index: dict[str, list[dict]] = {}
    for row in registry:
        for field in ("display_name", "source_name", "normalized_name", "latin_name"):
            value = row.get(field, "").strip()
            if value:
                index.setdefault(normalise(value.replace("_", " ")), []).append(row)
    entries, stated_total = plan_entries(repo)
    matched_ids: set[str] = set()
    rows = []
    seen: dict[str, str] = {}
    for entry in entries:
        key = normalise(entry["name"])
        hits = {r["plant_id"]: r for r in index.get(key, [])}
        status = (
            "exact-match" if len(hits) == 1 else "ambiguous-match" if hits else "no-registry-match"
        )
        repeat = seen.get(key)
        seen.setdefault(key, entry["section"])
        matched_ids.update(hits)
        rows.append(
            {
                "plan_section": entry["section"],
                "plan_name": entry["name"],
                "status": status,
                "registry_plant_ids": " ".join(sorted(hits)),
                "note": f"also listed under {repeat}" if repeat else "",
            }
        )
    by_name: dict[str, list[str]] = {}
    for row in registry:
        by_name.setdefault(normalise(row["display_name"].replace("_", " ")), []).append(
            row["plant_id"]
        )
    duplicate_candidates = [ids for ids in by_name.values() if len(ids) > 1]
    registry_only = [r for r in registry if r["plant_id"] not in matched_ids]
    sections = {}
    for entry in entries:
        sections.setdefault(entry["section"], [entry["declared"], 0])[1] += 1
    result = {
        "plan_entries": len(entries),
        "stated_total": stated_total,
        "registry_records": len(registry),
        "section_count_mismatches": {k: v for k, v in sections.items() if v[0] != v[1]},
        "exact": sum(r["status"] == "exact-match" for r in rows),
        "ambiguous": sum(r["status"] == "ambiguous-match" for r in rows),
        "plan_without_registry_match": [r for r in rows if r["status"] == "no-registry-match"],
        "repeated_in_plan": [r for r in rows if r["note"]],
        "registry_duplicate_name_candidates": duplicate_candidates,
        "unique_registry_records_matched": len(matched_ids),
        "registry_without_plan_entry": [
            {
                "plant_id": r["plant_id"],
                "display_name": r["display_name"],
                "category": r["category"],
                "source_scope": r.get("source_scope", ""),
            }
            for r in registry_only
        ],
        "rows": rows,
    }
    if write:
        (repo / OUT_CSV).parent.mkdir(parents=True, exist_ok=True)
        with (repo / OUT_CSV).open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        (repo / OUT_MD).write_text(_markdown(result), encoding="utf-8")
    return result


def _markdown(result: dict) -> str:
    lines = [
        "# Master plan to registry reconciliation",
        "",
        "Mechanical name matching only. No registry record was added, removed or merged, and no synonym,",
        "cultivar or taxonomic relationship is asserted; every item below needs a person's decision.",
        "",
        f"- Plan entries: {result['plan_entries']} (plan states {result['stated_total']})",
        f"- Registry records: {result['registry_records']}",
        f"- Plan entries with one exact registry match: {result['exact']}; ambiguous: {result['ambiguous']}; unmatched: {len(result['plan_without_registry_match'])}",
        f"- Registry records with no plan entry: {len(result['registry_without_plan_entry'])}",
        "",
        "## Plan entries without an exact registry match",
    ]
    lines += [
        f"- {r['plan_section']}: {r['plan_name']}" for r in result["plan_without_registry_match"]
    ] or ["- none"]
    lines += ["", "## Plan entries listed more than once"]
    lines += [
        f"- {r['plan_name']} ({r['plan_section']}; {r['note']})" for r in result["repeated_in_plan"]
    ] or ["- none"]
    lines += [
        "",
        "## Registry records whose names normalise identically (possible duplicates; not merged)",
    ]
    lines += [f"- {' / '.join(ids)}" for ids in result["registry_duplicate_name_candidates"]] or [
        "- none"
    ]
    lines += [
        "",
        f"Accounting: {result['unique_registry_records_matched']} registry records are named by the plan; the remaining "
        f"{len(result['registry_without_plan_entry'])} are listed below, giving {result['registry_records']}.",
        "",
        "## Registry records not named in the plan",
    ]
    lines += [
        f"- {r['plant_id']} ({r['category']}): {r['display_name']}"
        for r in result["registry_without_plan_entry"]
    ] or ["- none"]
    return "\n".join(lines) + "\n"


def summary_json(result: dict) -> str:
    return json.dumps({k: v for k, v in result.items() if k != "rows"}, indent=2)
