"""Secondary cross-reference of the plant registry against OpenPlantDB (CC0-1.0).

OpenPlantDB is an unreviewed compilation, so matches are corroboration leads only: nothing here
verifies taxonomy or horticultural claims. Fetch the data at a pinned commit, then run:

    python -m gardening.research.openplantdb DATA_DIR COMMIT_SHA
"""

from __future__ import annotations

import collections
import csv
import json
import re
import sys
from pathlib import Path

OUTPUT = Path("reports/OPENPLANTDB_CROSSREF.csv")
FIELDS = [
    "plant_id",
    "display_name",
    "registry_latin_name",
    "match_level",
    "matched_records",
    "species_level_slug",
    "species_level_name",
    "usda_zones",
    "sun",
    "water",
    "height_in",
    "category_agrees",
    "source_commit",
    "status",
]
CATEGORY_MAP = {
    "vegetable": {"vegetable"},
    "herb": {"herb"},
    "fruit": {"fruit", "berry"},
    "flower-annual": {"flower"},
    "flower-perennial": {"flower"},
    "flower-bulb": {"flower"},
    "ornamental": {"flower"},
    "native": {"flower", "herb"},
    "vine": {"flower", "fruit"},
    "shrub-tree": {"flower", "fruit"},
    "perennial-edible": {"vegetable", "herb", "fruit"},
}


def species_key(name: str) -> str:
    name = re.sub(r"'[^']*'", " ", name or "")
    words = re.sub(r"[^a-z ]", " ", name.lower().replace(" x ", " ")).split()
    words = [w for w in words if w not in {"subsp", "var", "ssp", "cv", "f"}]
    return " ".join(words[:2])


def _span(value: dict | None) -> str:
    value = value or {}
    low, high = value.get("min"), value.get("max")
    return "" if low is None and high is None else f"{low}-{high}"


def crossref(registry: list[dict], plants: list[dict], commit: str) -> list[dict]:
    by_species: dict[str, list[dict]] = collections.defaultdict(list)
    for plant in plants:
        by_species[species_key(plant.get("scientific_name", ""))].append(plant)
    rows = []
    for record in registry:
        matches = by_species.get(species_key(record["latin_name"]), [])
        genus_only = (
            [
                p
                for p in plants
                if species_key(p.get("scientific_name", "")).split(" ")[:1]
                == species_key(record["latin_name"]).split(" ")[:1]
            ]
            if not matches
            else []
        )
        plain = [p for p in matches if "'" not in p.get("scientific_name", "")]
        best = (plain or matches or [None])[0]
        level = "species" if matches else ("genus-only" if genus_only else "none")
        rows.append(
            {
                "plant_id": record["plant_id"],
                "display_name": record["display_name"],
                "registry_latin_name": record["latin_name"],
                "match_level": level,
                "matched_records": len(matches) if matches else len(genus_only),
                "species_level_slug": best["slug"] if best else "",
                "species_level_name": best["scientific_name"] if best else "",
                "usda_zones": _span(best.get("usda_zones")) if best else "",
                "sun": best.get("sun", "") if best else "",
                "water": best.get("water", "") if best else "",
                "height_in": _span(best.get("height_in")) if best else "",
                "category_agrees": bool(
                    best and best.get("category") in CATEGORY_MAP.get(record["category"], set())
                ),
                "source_commit": commit,
                "status": "secondary-lead-unverified",
            }
        )
    return rows


def main(argv: list[str]) -> int:
    data_dir, commit = Path(argv[0]), argv[1]
    plants = json.loads((data_dir / "plants.json").read_text(encoding="utf-8"))
    with open("plant_registry.csv", newline="", encoding="utf-8") as handle:
        registry = list(csv.DictReader(handle))
    rows = crossref(registry, plants, commit)
    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(collections.Counter(r["match_level"] for r in rows), "->", OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
