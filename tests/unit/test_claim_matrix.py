from pathlib import Path

import pytest

from gardening.config import find_repository_root
from gardening.verification import claim_matrix as cm

REPO = find_repository_root(__file__)
FULL = {
    "claim_text": "x", "source_title": "t", "organization": "o", "url": "https://e", "publication_date": "2025-01-01",
    "access_date": "2026-01-01", "supporting_passage": "exact text", "reviewer": "A. Botanist",
    "review_date": "2026-01-02", "status": "verified", "contradicts_claim_ids": "",
}


def test_verified_needs_passage_reviewer_and_dates():
    assert cm.claim_outcome(FULL) == "VERIFIED"
    for field in ("supporting_passage", "reviewer", "review_date", "access_date"):
        assert cm.claim_outcome({**FULL, field: ""}) == "UNRESOLVED"


def test_conflict_or_contradiction_is_disputed_even_if_marked_verified():
    assert cm.claim_outcome({**FULL, "status": "conflicting-evidence"}) == "DISPUTED"
    assert cm.claim_outcome({**FULL, "contradicts_claim_ids": "other"}) == "DISPUTED"


def test_plant_not_verified_when_only_taxonomy_is_verified():
    outcomes = {c: "UNRESOLVED" for c in cm.CATEGORIES}
    outcomes["accepted_name_and_authority"] = "VERIFIED"
    assert cm.plant_outcome(outcomes) == "UNRESOLVED"
    assert cm.plant_outcome({c: "VERIFIED" for c in cm.CATEGORIES}) == "VERIFIED"
    assert cm.plant_outcome({**outcomes, "toxicity_invasiveness_cautions": "DISPUTED"}) == "DISPUTED"
    assert cm.category_outcome([]) == "UNRESOLVED"


def test_committed_matrix_covers_all_plants_and_overclaims_nothing():
    rows = cm.build_matrix(REPO)
    assert len(rows) == 137
    assert cm.summarize(rows)["VERIFIED"] == 0
    arugula = next(r for r in rows if r["plant_id"] == "plant-arugula")
    assert arugula["accepted_name_and_authority"] == "DISPUTED" and arugula["overall_outcome"] == "DISPUTED"
    assert (REPO / cm.MATRIX_FILE).read_text(encoding="utf-8") == cm.render_matrix(rows)


def test_unknown_category_or_claim_is_rejected(tmp_path: Path):
    (tmp_path / "claims").mkdir()
    (tmp_path / "plant_registry.csv").write_text("plant_id\np1\n")
    (tmp_path / "claims/CLAIM_SOURCES.csv").write_text("claim_id,plant_id,status\nc1,p1,verified\n")
    (tmp_path / cm.CATEGORY_FILE).write_text("claim_id,category\nc1,bogus\n")
    with pytest.raises(cm.ClaimMatrixError):
        cm.build_matrix(tmp_path)
    (tmp_path / cm.CATEGORY_FILE).write_text("claim_id,category\nzz,accepted_name_and_authority\n")
    with pytest.raises(cm.ClaimMatrixError):
        cm.build_matrix(tmp_path)
