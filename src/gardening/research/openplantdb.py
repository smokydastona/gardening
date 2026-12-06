"""Secondary cross-reference of the plant registry against OpenPlantDB (CC0-1.0).

OpenPlantDB is an unreviewed compilation, so matches are corroboration leads only: nothing here
verifies taxonomy or horticultural claims. Fetch the data at a pinned commit, then run:

    python -m gardening.research.openplantdb DATA_DIR COMMIT_SHA --expected-blob-sha BLOB_SHA
"""

from __future__ import annotations

import argparse
import collections
import csv
import hashlib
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
    "source_dataset_sha256",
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
    match = re.match(r"^\s*([A-Z][a-z]+)\s+([a-z]+)\b", name or "")
    if not match or match.group(2) in {"sp", "spp", "subsp", "ssp", "var", "sect", "cv", "x"}:
        return ""
    return f"{match.group(1).lower()} {match.group(2)}"


def genus_key(name: str) -> str:
    match = re.match(r"^\s*([A-Z][a-z]+)\b", name or "")
    return match.group(1).lower() if match else ""


def _span(value: dict | None) -> str:
    value = value or {}
    low, high = value.get("min"), value.get("max")
    return "" if low is None and high is None else f"{low}-{high}"


def crossref(
    registry: list[dict], plants: list[dict], commit: str, dataset_sha256: str = ""
) -> list[dict]:
    by_species: dict[str, list[dict]] = collections.defaultdict(list)
    by_genus: dict[str, list[dict]] = collections.defaultdict(list)
    for plant in plants:
        name = plant.get("scientific_name", "")
        species, genus = species_key(name), genus_key(name)
        if species:
            by_species[species].append(plant)
        if genus:
            by_genus[genus].append(plant)
    rows = []
    for record in registry:
        name = record["latin_name"]
        species, genus = species_key(name), genus_key(name)
        matches = by_species.get(species, []) if species else []
        genus_only = by_genus.get(genus, []) if not matches and genus else []
        best = matches[0] if len(matches) == 1 else None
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
                "category_agrees": (
                    best.get("category") in CATEGORY_MAP.get(record["category"], set())
                    if best
                    else ""
                ),
                "source_commit": commit,
                "source_dataset_sha256": dataset_sha256,
                "status": "secondary-lead-unverified",
            }
        )
    return rows


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Generate unverified OpenPlantDB research leads.")
    parser.add_argument("data_dir", type=Path)
    parser.add_argument("commit", help="Full upstream commit SHA, independently checked")
    parser.add_argument("--expected-blob-sha", required=True, help="Git blob SHA from that commit")
    args = parser.parse_args(argv)
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit) or not re.fullmatch(
        r"[0-9a-f]{40}", args.expected_blob_sha
    ):
        parser.error("commit and expected blob must be full lowercase Git SHA-1 values")
    data = (args.data_dir / "plants.json").read_bytes()
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    if blob != args.expected_blob_sha:
        parser.error("dataset does not match the expected upstream Git blob")
    plants = json.loads(data)
    if not isinstance(plants, list) or not all(isinstance(plant, dict) for plant in plants):
        parser.error("dataset must be a JSON array of plant objects")
    with open("plant_registry.csv", newline="", encoding="utf-8") as handle:
        registry = list(csv.DictReader(handle))
    rows = crossref(registry, plants, args.commit, hashlib.sha256(data).hexdigest())
    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(collections.Counter(r["match_level"] for r in rows), "->", OUTPUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
