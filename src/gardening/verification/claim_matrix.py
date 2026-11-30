"""Per-plant claim-level verification matrix.

Rolls individual claims (claims/CLAIM_SOURCES.csv) up into one outcome per plant and claim category.
A plant is never "verified" because one category (e.g. taxonomy) is verified: every required category
must independently be verified. Outcomes are VERIFIED, DISPUTED or UNRESOLVED only.
"""

from __future__ import annotations

import csv
import io
from collections import Counter
from pathlib import Path

CATEGORIES = (
    "accepted_name_and_authority",
    "synonyms_and_common_names",
    "bc_native_or_introduced_status",
    "regional_suitability_errington",
    "hardiness_exposure_soil_moisture",
    "flowering_fruiting_propagation",
    "toxicity_invasiveness_cautions",
)
OUTCOMES = ("VERIFIED", "DISPUTED", "UNRESOLVED")
CATEGORY_FILE = "claims/CLAIM_CATEGORIES.csv"
MATRIX_FILE = "reports/PLANT_CLAIM_MATRIX.csv"
CATEGORY_REPORT_FILE = "reports/CLAIM_CATEGORY_REPORT.csv"
PACKET_DIR = "reports/reviewer_packets"

_VERIFIED_STATUSES = {"verified", "approved"}
_DISPUTED_STATUSES = {"conflicting-evidence", "requires-resolution", "rejected"}
# A claim needs all of these to count as verified. Mentioning a plant is not enough: the passage must
# be the exact text supporting the assertion, and a named human reviewer must have signed it off.
_REQUIRED_FOR_VERIFIED = (
    "claim_text",
    "source_title",
    "organization",
    "url",
    "publication_date",
    "access_date",
    "supporting_passage",
    "reviewer",
    "review_date",
)


class ClaimMatrixError(ValueError):
    pass


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def _norm(value: str) -> str:
    return "-".join(value.strip().casefold().replace("_", " ").split())


def claim_outcome(claim: dict[str, str]) -> str:
    status = _norm(claim.get("status", ""))
    if status in _DISPUTED_STATUSES or claim.get("contradicts_claim_ids", "").strip():
        return "DISPUTED"
    if status in _VERIFIED_STATUSES and all(
        claim.get(field, "").strip() for field in _REQUIRED_FOR_VERIFIED
    ):
        return "VERIFIED"
    return "UNRESOLVED"


def category_outcome(outcomes: list[str]) -> str:
    if "DISPUTED" in outcomes:
        return "DISPUTED"
    if outcomes and all(outcome == "VERIFIED" for outcome in outcomes):
        return "VERIFIED"
    return "UNRESOLVED"


def plant_outcome(category_outcomes: dict[str, str]) -> str:
    values = [category_outcomes[category] for category in CATEGORIES]
    if "DISPUTED" in values:
        return "DISPUTED"
    if all(value == "VERIFIED" for value in values):
        return "VERIFIED"
    return "UNRESOLVED"


def build_matrix(repository: Path) -> list[dict[str, str]]:
    plants = [row["plant_id"] for row in _read(repository / "plant_registry.csv")]
    claims = {row["claim_id"]: row for row in _read(repository / "claims" / "CLAIM_SOURCES.csv")}
    category_path = repository / CATEGORY_FILE
    mapping = _read(category_path) if category_path.is_file() else []
    by_plant: dict[str, dict[str, list[str]]] = {
        plant: {c: [] for c in CATEGORIES} for plant in plants
    }
    for row in mapping:
        claim_id, category = row["claim_id"].strip(), row["category"].strip()
        if category not in CATEGORIES:
            raise ClaimMatrixError(f"{claim_id}: unknown claim category {category!r}")
        claim = claims.get(claim_id)
        if claim is None:
            raise ClaimMatrixError(f"{CATEGORY_FILE}: unknown claim_id {claim_id!r}")
        plant = claim["plant_id"].strip()
        if plant not in by_plant:
            raise ClaimMatrixError(f"{claim_id}: claim is not attached to a registered plant")
        by_plant[plant][category].append(claim_outcome(claim))
    rows = []
    for plant in plants:
        outcomes = {c: category_outcome(by_plant[plant][c]) for c in CATEGORIES}
        row = {"plant_id": plant, "overall_outcome": plant_outcome(outcomes)}
        for category in CATEGORIES:
            row[category] = outcomes[category]
            row[f"{category}_claims"] = str(len(by_plant[plant][category]))
        rows.append(row)
    return rows


def matrix_fieldnames() -> list[str]:
    names = ["plant_id", "overall_outcome"]
    for category in CATEGORIES:
        names += [category, f"{category}_claims"]
    return names


def render_matrix(rows: list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=matrix_fieldnames(), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def summarize(rows: list[dict[str, str]]) -> dict[str, int]:
    counts = Counter(row["overall_outcome"] for row in rows)
    return {outcome: counts.get(outcome, 0) for outcome in OUTCOMES}


def category_report(repository: Path) -> list[dict[str, str]]:
    """Claim-level counts per category (not plant totals); also shows plants with no claim at all."""
    claims = {row["claim_id"]: row for row in _read(repository / "claims" / "CLAIM_SOURCES.csv")}
    category_path = repository / CATEGORY_FILE
    mapping = _read(category_path) if category_path.is_file() else []
    counts = {c: Counter() for c in CATEGORIES}
    for row in mapping:
        if row["category"] in counts and row["claim_id"] in claims:
            counts[row["category"]][claim_outcome(claims[row["claim_id"]])] += 1
    plants = build_matrix(repository)
    rows = []
    for category in CATEGORIES:
        plant_counts = Counter(plant[category] for plant in plants)
        rows.append(
            {
                "category": category,
                "claims_verified": str(counts[category]["VERIFIED"]),
                "claims_disputed": str(counts[category]["DISPUTED"]),
                "claims_unresolved": str(counts[category]["UNRESOLVED"]),
                "plants_verified": str(plant_counts["VERIFIED"]),
                "plants_disputed": str(plant_counts["DISPUTED"]),
                "plants_unresolved": str(plant_counts["UNRESOLVED"]),
            }
        )
    return rows


def render_category_report(rows: list[dict[str, str]]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def write_matrix(repository: Path, output: Path | None = None) -> Path:
    target = output or repository / MATRIX_FILE
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(render_matrix(build_matrix(repository)), encoding="utf-8", newline="")
    if output is None:
        (repository / CATEGORY_REPORT_FILE).write_text(
            render_category_report(category_report(repository)), encoding="utf-8", newline=""
        )
    return target


_PACKET_FIELDS = (
    ("latin_name", "Latin name as recorded"),
    ("family", "Family as recorded"),
    ("life_cycle", "Life cycle as recorded"),
    ("light_notes", "Light notes as recorded"),
    ("soil_notes", "Soil notes as recorded"),
    ("water_notes", "Water notes as recorded"),
    ("frost_notes", "Frost notes as recorded"),
    ("pests_diseases", "Pests/diseases as recorded"),
)


def _cell(value: str) -> str:
    return " ".join(value.split()).replace("|", "/") or "-"


def render_packet(
    plant: dict[str, str],
    matrix_row: dict[str, str],
    claims: list[dict[str, str]],
    calendar: list[dict[str, str]],
) -> str:
    lines = [
        f"# Reviewer packet: {plant['display_name']} (`{plant['plant_id']}`)",
        "",
        "Generated; do not edit. Fields below are **as recorded and unreviewed**; recording a value here is not verification.",
        f"Current overall outcome: **{matrix_row['overall_outcome']}**.",
        "",
        "## Recorded values (unreviewed)",
        "",
    ]
    lines += [f"- {label}: {_cell(plant.get(field, ''))}" for field, label in _PACKET_FIELDS]
    lines += ["", "## Calendar references (exact normalized-name match only)", ""]
    lines += [
        f"- {_cell(r['section'])} / {_cell(r['months'])}: {_cell(r['plant_text'])} ({r['entry_count']} entries)"
        for r in calendar
    ] or ["- none matched; the calendar may name this plant differently."]
    lines += ["", "## Claims by category", "", "| Category | Outcome | Claims |", "|---|---|---|"]
    lines += [
        f"| {category} | {matrix_row[category]} | {matrix_row[category + '_claims']} |"
        for category in CATEGORIES
    ]
    lines += ["", "## Existing claims", ""]
    lines += [
        f"- `{c['claim_id']}` [{claim_outcome(c)}]: {_cell(c['claim_text'])} (source: {_cell(c['source_title'])}; {_cell(c['url'])})"
        for c in claims
    ] or ["- none"]
    lines += [
        "",
        "## Reviewer sign-off",
        "",
        "A claim counts only with its own source, exact supporting passage, publication and access dates, reviewer and review date.",
        "A source that merely mentions the plant does not support a claim. Add claims to `claims/CLAIM_SOURCES.csv`",
        "and `claims/CLAIM_CATEGORIES.csv`; never bulk-mark.",
        "",
        "| Category | Source | Exact supporting passage | Access date | Outcome | Reviewer | Date |",
        "|---|---|---|---|---|---|---|",
    ]
    lines += [f"| {category} |  |  |  |  |  |  |" for category in CATEGORIES]
    return "\n".join(lines) + "\n"


def build_packets(repository: Path) -> dict[str, str]:
    registry = _read(repository / "plant_registry.csv")
    matrix = {row["plant_id"]: row for row in build_matrix(repository)}
    claims = _read(repository / "claims" / "CLAIM_SOURCES.csv")
    calendar_path = repository / "errington_calendar_plant_summary.csv"
    calendar = _read(calendar_path) if calendar_path.is_file() else []
    packets = {}
    for plant in registry:
        key = plant["normalized_name"].strip().casefold()
        packets[f"{plant['plant_id']}.md"] = render_packet(
            plant,
            matrix[plant["plant_id"]],
            [c for c in claims if c["plant_id"] == plant["plant_id"]],
            [r for r in calendar if key and r["plant_normalized"].strip().casefold() == key],
        )
    return packets


def write_packets(repository: Path) -> int:
    target = repository / PACKET_DIR
    target.mkdir(parents=True, exist_ok=True)
    packets = build_packets(repository)
    for stale in target.glob("*.md"):
        if stale.name not in packets:
            stale.unlink()
    for name, text in packets.items():
        (target / name).write_text(text, encoding="utf-8", newline="")
    return len(packets)
