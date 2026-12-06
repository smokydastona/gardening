from pathlib import Path

import pytest

from gardening.config import find_repository_root
from gardening.verification import claim_matrix as cm

REPO = find_repository_root(__file__)
FULL = {
    "claim_text": "x",
    "source_title": "t",
    "organization": "o",
    "url": "https://e",
    "publication_date": "2025-01-01",
    "access_date": "2026-01-01",
    "supporting_passage": "exact text",
    "reviewer": "A. Botanist",
    "review_date": "2026-01-02",
    "status": "verified",
    "contradicts_claim_ids": "",
}


def test_verified_needs_passage_reviewer_and_dates():
    assert cm.claim_outcome(FULL) == "VERIFIED"
    for field in ("supporting_passage", "reviewer", "review_date", "access_date"):
        assert cm.claim_outcome({**FULL, field: ""}) == "UNRESOLVED"


def test_conflict_or_contradiction_is_disputed_even_if_marked_verified():
    assert cm.claim_outcome({**FULL, "status": "conflicting-evidence"}) == "DISPUTED"
    assert cm.claim_outcome({**FULL, "contradicts_claim_ids": "other"}) == "DISPUTED"


def test_one_sided_contradiction_reaches_matrix_dashboard_and_packets(tmp_path: Path):
    import csv

    from gardening.verification.dashboard import _claim_metrics

    (tmp_path / "claims").mkdir()
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,normalized_name\np1,First,first\np2,Second,second\n"
    )
    claims = [
        {"claim_id": "c1", "plant_id": "p1", **FULL, "contradicts_claim_ids": "c2"},
        {"claim_id": "c2", "plant_id": "p2", **FULL},
    ]
    with (tmp_path / "claims/CLAIM_SOURCES.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(claims[0]))
        writer.writeheader()
        writer.writerows(claims)
    (tmp_path / cm.CATEGORY_FILE).write_text(
        "claim_id,category\nc1,accepted_name_and_authority\nc2,regional_suitability_errington\n"
    )
    matrix = {row["plant_id"]: row for row in cm.build_matrix(tmp_path)}
    assert matrix["p1"]["accepted_name_and_authority"] == "DISPUTED"
    assert matrix["p2"]["regional_suitability_errington"] == "DISPUTED"
    categories = {row["category"]: row for row in cm.category_report(tmp_path)}
    assert categories["regional_suitability_errington"]["claims_disputed"] == "1"
    assert _claim_metrics(tmp_path)["disputed_claims"] == 2
    assert "`c2` [DISPUTED]" in cm.build_packets(tmp_path)["p2.md"]
    cm.write_matrix(tmp_path)
    with (tmp_path / cm.CONTRADICTION_REPORT_FILE).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1
    assert rows[0]["claim_id"] == "c1"
    assert rows[0]["contradicts_claim_id"] == "c2"
    assert rows[0]["other_source_url"] == FULL["url"]
    assert rows[0]["reference_status"] == "found"


def test_contradiction_register_preserves_unlinked_and_missing_references():
    rows = cm.contradiction_report([
        {"claim_id": "a", "status": "conflicting-evidence"},
        {"claim_id": "b", "status": "verified", "contradicts_claim_ids": "missing; missing"},
    ])
    assert [(row["claim_id"], row["contradicts_claim_id"], row["reference_status"]) for row in rows] == [
        ("a", "", "not linked"), ("b", "missing", "missing"),
    ]


def test_plant_not_verified_when_only_taxonomy_is_verified():
    outcomes = {c: "UNRESOLVED" for c in cm.CATEGORIES}
    outcomes["accepted_name_and_authority"] = "VERIFIED"
    assert cm.plant_outcome(outcomes) == "UNRESOLVED"
    assert cm.plant_outcome({c: "VERIFIED" for c in cm.CATEGORIES}) == "VERIFIED"
    assert (
        cm.plant_outcome({**outcomes, "toxicity_invasiveness_cautions": "DISPUTED"}) == "DISPUTED"
    )
    assert cm.category_outcome([]) == "UNRESOLVED"


def test_committed_matrix_covers_all_plants_and_overclaims_nothing():
    rows = cm.build_matrix(REPO)
    assert len(rows) == 137
    assert cm.summarize(rows)["VERIFIED"] == 0
    arugula = next(r for r in rows if r["plant_id"] == "plant-arugula")
    assert (
        arugula["accepted_name_and_authority"] == "DISPUTED"
        and arugula["overall_outcome"] == "DISPUTED"
    )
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


def _repo(tmp_path: Path, claim: dict[str, str]) -> Path:
    import csv

    (tmp_path / "claims").mkdir()
    (tmp_path / "plant_registry.csv").write_text("plant_id\np1\n")
    fields = list(claim)
    with (tmp_path / "claims/CLAIM_SOURCES.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=["claim_id", "plant_id", *fields])
        writer.writeheader()
        writer.writerow({"claim_id": "c1", "plant_id": "p1", **claim})
    (tmp_path / cm.CATEGORY_FILE).write_text(
        "claim_id,category\nc1,regional_suitability_errington\n"
    )
    return tmp_path


@pytest.mark.parametrize(
    "field",
    ["url", "supporting_passage", "reviewer", "review_date", "organization", "source_title"],
)
def test_removing_any_evidence_element_invalidates_verification(tmp_path: Path, field: str):
    (tmp_path / "ok").mkdir()
    (tmp_path / "bad").mkdir()
    verified = cm.build_matrix(_repo(tmp_path / "ok", FULL))[0]
    assert verified["regional_suitability_errington"] == "VERIFIED"
    broken = cm.build_matrix(_repo(tmp_path / "bad", {**FULL, field: ""}))[0]
    assert broken["regional_suitability_errington"] == "UNRESOLVED"
    assert broken["overall_outcome"] == "UNRESOLVED"


def test_category_report_counts_claims_not_just_plants():
    rows = {r["category"]: r for r in cm.category_report(REPO)}
    assert set(rows) == set(cm.CATEGORIES)
    assert int(rows["accepted_name_and_authority"]["claims_disputed"]) >= 2
    assert sum(int(r["claims_verified"]) for r in rows.values()) == 0
    assert (REPO / cm.CATEGORY_REPORT_FILE).read_text(
        encoding="utf-8"
    ) == cm.render_category_report(list(rows.values()))


def test_retrieved_evidence_hashes_match_preserved_relay_bodies():
    import csv
    import hashlib
    import re

    claims = {
        r["claim_id"]: r
        for r in csv.DictReader((REPO / "claims/CLAIM_SOURCES.csv").open(encoding="utf-8"))
    }
    checked = quoted = 0
    for claim in claims.values():
        match = re.search(r"relay (\S+)/(\d{3})", claim["source_version"])
        if not match:
            continue
        folder = REPO / "research_evidence/relay" / match.group(1)
        body = next(folder.glob(f"{match.group(2)}_*.body"))
        assert hashlib.sha256(body.read_bytes()).hexdigest() == claim["source_sha256"], claim[
            "claim_id"
        ]
        passage = claim["supporting_passage"].strip()
        assert passage
        if passage.startswith('"'):
            import html

            text = re.sub(
                r"<(script|style).*?</\\1>", "", body.read_text(errors="ignore"), flags=re.S | re.I
            )
            text = " ".join(html.unescape(re.sub(r"<[^>]+>", " ", text)).split())
            assert passage.strip('"') in text, (
                f"{claim['claim_id']}: quoted passage not found in preserved source"
            )
            quoted += 1
        checked += 1
    assert checked == 8 and quoted == 3


def test_adjudication_records_positions_without_deciding():
    import csv

    claims = {
        r["claim_id"]
        for r in csv.DictReader((REPO / "claims/CLAIM_SOURCES.csv").open(encoding="utf-8"))
    }
    rows = list(csv.DictReader((REPO / "claims/TAXON_ADJUDICATIONS.csv").open(encoding="utf-8")))
    assert len(rows) >= 3 and {r["claim_id"] for r in rows} <= claims
    assert len({r["authority"] for r in rows}) == len(rows)
    for row in rows:
        assert (
            row["why_it_differs"].strip()
            and row["authority"].strip()
            and row["name_as_treated"].strip()
        )
        # automated retrieval can never record a human decision
        assert (
            row["decision_status"] == "pending-human-review"
            and not row["decided_by"]
            and not row["decision_date"]
        )


def test_reviewer_packets_cover_every_plant_and_never_pre_fill_sign_off():
    packets = cm.build_packets(REPO)
    assert len(packets) == 137
    arugula = packets["plant-arugula.md"]
    assert "arugula-identity-gbif" in arugula and "unreviewed" in arugula
    for text in packets.values():
        assert text.count("|  |  |  |  |  |  |") == len(cm.CATEGORIES)
    folder = REPO / cm.PACKET_DIR
    assert {p.name for p in folder.glob("*.md")} == set(packets)
    assert all(
        (folder / name).read_text(encoding="utf-8") == text for name, text in packets.items()
    )


def test_illustration_review_sheet_is_blank_and_blocked(tmp_path):
    from pathlib import Path

    from gardening.illustrations import review_sheet

    rows = review_sheet.build(Path(__file__).resolve().parents[2], write=False)
    assert len(rows) == 137
    assert all(r["reviewer"] == "" and r["identity"] == "" for r in rows)
    assert all("no human sign-off" in r["blockers"] for r in rows)
    assert all(r["taxonomy_outcome"] != "VERIFIED" for r in rows)
