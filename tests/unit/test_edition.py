from __future__ import annotations

import csv
from pathlib import Path

from gardening import cli
from gardening.edition.coverage import write_coverage, write_templates
from gardening.edition.spec import JOURNAL_SHEETS, PHOTO_STAGES, REFERENCE_TABLES


def _repo(tmp_path: Path) -> Path:
    (tmp_path / "plant_registry_enriched.csv").write_text(
        "plant_id,display_name,latin_name,family,growth_habit\n"
        "plant-a,A,Aus bus,Fam,Species-specific placeholder\n",
        encoding="utf-8",
    )
    return tmp_path


def test_coverage_counts_only_real_values_and_marks_photos_missing(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    profile, photos = write_coverage(repo)
    row = next(csv.DictReader(profile.open(encoding="utf-8")))
    assert row["Identity (recorded/total)"] == "3/11"
    assert row["Botany (recorded/total)"] == "0/10"
    photo = next(csv.DictReader(photos.open(encoding="utf-8")))
    assert all(photo[stage] == "missing" for stage in PHOTO_STAGES)


def test_templates_are_header_only(tmp_path: Path) -> None:
    paths = write_templates(tmp_path)
    assert len(paths) == len(JOURNAL_SHEETS) + len(REFERENCE_TABLES)
    assert all(len(p.read_text(encoding="utf-8").splitlines()) == 1 for p in paths)


def test_edition_cli(tmp_path: Path) -> None:
    repo = _repo(tmp_path)
    assert cli.main(["--repo", str(repo), "edition", "coverage"]) == 0
    assert (repo / "reports" / "PROFILE_COVERAGE.csv").exists()


def test_publish_gate_fails_on_unverified_records(tmp_path: Path) -> None:
    from gardening.edition.gate import validate_publish

    repo = _repo(tmp_path)
    (repo / "plant_verification_register.csv").write_text(
        "plant_id,taxonomy_status,cultivar_status,illustration_status\n"
        "plant-a,pending-verification,verified,verified\n",
        encoding="utf-8",
    )
    (repo / "claims").mkdir()
    (repo / "claims" / "CLAIM_SOURCES.csv").write_text(
        "claim_id,claim_scope,plant_id,url,access_date,page_or_section\n"
        "c1,plant,plant-zzz,,,\n",
        encoding="utf-8",
    )
    (repo / "educational_figures").mkdir()
    (repo / "educational_figures" / "figure_manifest.csv").write_text(
        "figure_id,filename,approval_status\nFIG-001,x.png,CONCEPT_PENDING_REVIEW\n",
        encoding="utf-8",
    )
    failures = "\n".join(validate_publish(repo))
    for expected in ("taxonomy", "profile coverage", "orphan claims", "FIG-001", "figures: 1"):
        assert expected in failures
    assert "cultivar:" not in failures
    assert cli.main(["--repo", str(repo), "edition", "validate-publish"]) == 1


def test_publish_gate_can_scope_to_selected_plants(tmp_path: Path) -> None:
    import pytest

    from gardening.edition.gate import validate_publish

    repo = _repo(tmp_path)
    (repo / "plant_verification_register.csv").write_text(
        "plant_id,taxonomy_status,cultivar_status,illustration_status\n"
        "plant-a,verified,verified,verified\nplant-b,pending,pending,pending\n",
        encoding="utf-8",
    )
    (repo / "claims").mkdir()
    (repo / "claims" / "CLAIM_SOURCES.csv").write_text(
        "claim_id,claim_scope,plant_id,url,access_date,page_or_section\n"
        "c1,plant,plant-a,http://x,2026-01-01,p1\n",
        encoding="utf-8",
    )
    failures = "\n".join(validate_publish(repo, {"plant-a"}))
    assert "taxonomy" not in failures and "claims:" not in failures
    assert "profile coverage" in failures
    assert "illustration assets:" in failures
    with pytest.raises(ValueError):
        validate_publish(repo, {"plant-zzz"})


def test_figure_status_alone_cannot_pass_publish_gate(tmp_path: Path) -> None:
    from gardening.edition.gate import validate_publish

    repo = _repo(tmp_path)
    (repo / "plant_verification_register.csv").write_text(
        "plant_id,taxonomy_status,cultivar_status,illustration_status\n"
        "plant-a,verified,verified,verified\n",
        encoding="utf-8",
    )
    (repo / "claims").mkdir()
    (repo / "claims" / "CLAIM_SOURCES.csv").write_text(
        "claim_id,claim_scope,plant_id,url,access_date,page_or_section\n"
        "c1,plant,plant-a,https://example.org,2026-01-01,p1\n",
        encoding="utf-8",
    )
    figures = repo / "educational_figures"
    figures.mkdir()
    (figures / "x.png").write_bytes(b"not a reviewed image")
    (figures / "figure_manifest.csv").write_text(
        "figure_id,filename,approval_status\nFIG-001,x.png,approved\n",
        encoding="utf-8",
    )
    assert "figures: 1 not approved" in "\n".join(validate_publish(repo))


def _prompt_repo(tmp_path: Path) -> Path:
    repo = _repo(tmp_path)
    (repo / "plant_registry_enriched.csv").write_text(
        "plant_id,display_name,latin_name,category\n"
        "plant-a,A,Aus bus,flower\nplant-b,B,Bus cus,vegetable\n",
        encoding="utf-8",
    )
    (repo / "plant_verification_register.csv").write_text(
        "plant_id,taxonomy_status\nplant-a,verified\nplant-b,requires-resolution\n",
        encoding="utf-8",
    )
    (repo / "educational_figures").mkdir()
    (repo / "educational_figures" / "figure_manifest.csv").write_text(
        "figure_id,title,description\nFIG-001,Plant Anatomy,Whole plant\n", encoding="utf-8"
    )
    return repo


def test_prompts_skip_unverified_taxonomy_unless_allowed(tmp_path: Path) -> None:
    from gardening.edition.prompts import generate_prompts

    repo = _prompt_repo(tmp_path)
    out = repo / "out"
    count, blocked = generate_prompts(repo, out)
    assert blocked == ["plant-b (requires-resolution)"]
    assert not (out / "plant-plate" / "plant-b.txt").exists()
    text = (out / "plant-plate" / "plant-a.txt").read_text(encoding="utf-8")
    assert "ERRINGTON_MASTER_STYLE_V1" in text and "Aus bus" in text and "IMAGE_QC_CHECK" in text
    assert (out / "figure" / "FIG-001.txt").exists()

    count_all, blocked_all = generate_prompts(repo, out, allow_unverified=True)
    assert blocked_all == [] and count_all > count
    assert "NAME UNVERIFIED" in (out / "root" / "plant-b.txt").read_text(encoding="utf-8")
    assert not (out / "pollinator" / "plant-b.txt").exists()
