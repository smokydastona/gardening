"""Per-candidate human review sheet. It records nothing and approves nothing.

The sheet lists every concept candidate with its gate blockers and blank decision columns for a human reviewer.
Approval still requires a hash-bound sidecar that passes ``publication_gate.publication_problem``.
"""

from __future__ import annotations

import csv
import hashlib
from pathlib import Path

from gardening.illustrations.publication_gate import ORGANS

CANDIDATES = "plant_illustrations/concept_candidates/candidate_manifest.csv"
MATRIX = "reports/PLANT_CLAIM_MATRIX.csv"
OUTPUT = "reports/ILLUSTRATION_REVIEW_SHEET.csv"
DECISIONS = [
    "reviewer",
    "reviewed_at_utc",
    "identity",
    "style",
    *ORGANS,
    "overall_suitability",
    "art_direction_standard",
    "rights_cleared",
    "notes",
]
FIELDS = [
    "plant_id",
    "display_name",
    "file",
    "sha256",
    "file_ok",
    "taxonomy_outcome",
    "blockers",
    *DECISIONS,
]


def _read(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def build(repo: Path, write: bool = True) -> list[dict[str, str]]:
    repo = Path(repo)
    manifest = repo / CANDIDATES
    if not manifest.exists():
        candidates = sorted(
            (repo / "plant_illustrations/concept_candidates").glob("*manifest*.csv")
        )
        if not candidates:
            raise FileNotFoundError("candidate manifest not found")
        manifest = candidates[0]
    taxonomy = {r["plant_id"]: r["accepted_name_and_authority"] for r in _read(repo / MATRIX)}
    rows = []
    for item in _read(manifest):
        image = manifest.parent / item["filename"]
        ok = image.is_file() and hashlib.sha256(image.read_bytes()).hexdigest() == item["sha256"]
        outcome = taxonomy.get(item["plant_id"], "UNRESOLVED")
        blockers = ["no human sign-off", "rights not cleared"]
        if outcome != "VERIFIED":
            blockers.insert(0, f"taxonomy {outcome.lower()}")
        if not ok:
            blockers.insert(0, "file missing or hash mismatch")
        rows.append(
            {
                "plant_id": item["plant_id"],
                "display_name": item["display_name"],
                "file": image.name,
                "sha256": item["sha256"],
                "file_ok": "yes" if ok else "NO",
                "taxonomy_outcome": outcome,
                "blockers": "; ".join(blockers),
                **{k: "" for k in DECISIONS},
            }
        )
    if write:
        out = repo / OUTPUT
        out.parent.mkdir(parents=True, exist_ok=True)
        with out.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    return rows
