"""Gap registers and printable templates for the complete edition.

Nothing here supplies horticultural facts: values copied from the registry stay unverified,
and every unfilled item is reported as missing rather than inferred.
"""

from __future__ import annotations

import csv
from pathlib import Path

from gardening.edition.spec import (
    JOURNAL_SHEETS,
    PHOTO_STAGES,
    PLACEHOLDER_MARKERS,
    PROFILE_SECTIONS,
    REFERENCE_TABLES,
)


def _recorded(value: str | None) -> bool:
    text = (value or "").strip().lower()
    return bool(text) and not any(marker in text for marker in PLACEHOLDER_MARKERS)


def _write_csv(path: Path, header: list[str], rows: list[list[str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(header)
        writer.writerows(rows)


def _registry(repository: Path) -> list[dict[str, str]]:
    with (repository / "plant_registry_enriched.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def profile_coverage(repository: Path) -> tuple[list[str], list[list[str]]]:
    header = ["plant_id", "display_name"] + [f"{s} (recorded/total)" for s in PROFILE_SECTIONS]
    header += ["fields_missing", "review_status"]
    rows = []
    for plant in _registry(repository):
        cells, missing = [], 0
        for fields in PROFILE_SECTIONS.values():
            done = sum(1 for column in fields.values() if column and _recorded(plant.get(column)))
            missing += len(fields) - done
            cells.append(f"{done}/{len(fields)}")
        rows.append([plant["plant_id"], plant["display_name"], *cells, str(missing), "unverified"])
    return header, rows


def photo_coverage(repository: Path) -> tuple[list[str], list[list[str]]]:
    header = ["plant_id", "display_name", *PHOTO_STAGES]
    rows = [
        [p["plant_id"], p["display_name"], *["missing"] * len(PHOTO_STAGES)]
        for p in _registry(repository)
    ]
    return header, rows


def write_coverage(repository: Path, output: Path | None = None) -> list[Path]:
    output = output or repository / "reports"
    written = []
    for name, (header, rows) in (
        ("PROFILE_COVERAGE.csv", profile_coverage(repository)),
        ("PHOTO_COVERAGE.csv", photo_coverage(repository)),
    ):
        _write_csv(output / name, header, rows)
        written.append(output / name)
    return written


def write_templates(repository: Path) -> list[Path]:
    written = []
    for name, columns in JOURNAL_SHEETS.items():
        path = repository / "field_journal" / f"{name}.csv"
        _write_csv(path, list(columns), [])
        written.append(path)
    for name, columns in REFERENCE_TABLES.items():
        path = repository / "reference_tables" / f"{name}.csv"
        _write_csv(path, list(columns), [])
        written.append(path)
    return written
