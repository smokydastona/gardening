"""Pre-publication gate for the complete edition (`gardening edition validate-publish`)."""

from __future__ import annotations

import csv
from pathlib import Path

from gardening.edition.coverage import profile_coverage
from gardening.edition.spec import JOURNAL_SHEETS, REFERENCE_TABLES

MIN_PROFILE_COVERAGE = 0.80
VERIFIED = {"verified", "approved", "human-reviewed-approved"}


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _status_failures(rows, column: str, label: str) -> list[str]:
    bad = [r["plant_id"] for r in rows if r[column].strip().lower() not in VERIFIED]
    return [f"{label}: {len(bad)} plant(s) not verified (e.g. {', '.join(bad[:3])})"] if bad else []


def validate_publish(repository: Path, plants: set[str] | None = None) -> list[str]:
    """Check the whole edition, or only the plant-level records of `plants` (a sprint run)."""
    failures: list[str] = []
    register = _rows(repository / "plant_verification_register.csv")
    if plants:
        unknown = plants - {r["plant_id"] for r in register}
        if unknown:
            raise ValueError(f"unknown plant ID(s): {', '.join(sorted(unknown))}")
        register = [r for r in register if r["plant_id"] in plants]
    plant_ids = {r["plant_id"] for r in register}

    header, coverage = profile_coverage(repository)
    section_cols = [i for i, h in enumerate(header) if h.endswith("(recorded/total)")]
    low = []
    for row in coverage:
        if plants and row[0] not in plants:
            continue
        done = total = 0
        for i in section_cols:
            a, b = row[i].split("/")
            done, total = done + int(a), total + int(b)
        if done / total < MIN_PROFILE_COVERAGE:
            low.append(row[0])
    if low:
        failures.append(
            f"profile coverage: {len(low)} plant(s) below {MIN_PROFILE_COVERAGE:.0%} (e.g. {', '.join(low[:3])})"
        )

    failures += _status_failures(register, "taxonomy_status", "taxonomy")
    failures += _status_failures(register, "cultivar_status", "cultivar")
    failures += _status_failures(register, "illustration_status", "illustration")
    from gardening.publishing.encyclopedia_pdf import load_plant_illustrations

    try:
        published_illustrations = load_plant_illustrations(repository)
    except (OSError, ValueError) as error:
        failures.append(f"illustration assets: {error}")
    else:
        missing_illustrations = plant_ids - published_illustrations.keys()
        if missing_illustrations:
            failures.append(
                f"illustration assets: {len(missing_illustrations)} plant(s) lack a "
                "publication-eligible image"
            )

    claims = _rows(repository / "claims" / "CLAIM_SOURCES.csv")
    if plants:
        claims = [c for c in claims if c["plant_id"] in plants]
    uncited = [
        c["claim_id"]
        for c in claims
        if not (c["url"].strip() and c["access_date"].strip() and c["page_or_section"].strip())
    ]
    if uncited:
        failures.append(f"claims: {len(uncited)} lack URL, access date, or citation location")
    orphans = [
        c["claim_id"]
        for c in claims
        if c["claim_scope"] == "plant" and c["plant_id"] not in plant_ids
    ]
    if orphans:
        failures.append(f"orphan claims: {', '.join(orphans[:5])}")
    covered = {c["plant_id"] for c in claims if c["claim_scope"] == "plant"}
    unclaimed = plant_ids - covered
    if unclaimed:
        failures.append(f"claims: {len(unclaimed)} plant(s) have no plant-scoped claim")

    if plants:
        return failures

    tables = [repository / "reference_tables" / f"{n}.csv" for n in REFERENCE_TABLES]
    tables += [repository / "field_journal" / f"{n}.csv" for n in JOURNAL_SHEETS]
    for path in tables:
        if not path.exists():
            failures.append(f"missing required table: {path.relative_to(repository)}")
    for path in tables[: len(REFERENCE_TABLES)]:
        if path.exists() and len(_rows(path)) == 0:
            failures.append(f"empty reference table: {path.name}")

    figures = repository / "educational_figures"
    unapproved = []
    for fig in _rows(figures / "figure_manifest.csv"):
        if not (figures / fig["filename"]).exists():
            failures.append(f"{fig['figure_id']}: file missing")
        # The reader collection currently has no approved-figure publication path.
        # A manifest status by itself cannot establish a hash-bound human review.
        unapproved.append(fig["figure_id"])
    if unapproved:
        failures.append(
            f"figures: {len(unapproved)} not approved (e.g. {', '.join(unapproved[:3])})"
        )
    return failures
