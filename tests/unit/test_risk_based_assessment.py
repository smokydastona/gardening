from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from PIL import Image

from gardening.illustrations.evidence import check_evidence
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.publication_gate import (
    approval_metadata_sha256,
    publication_problem,
    sha256_file,
    sha256_json,
)
from gardening.research.assessment import MORPHOLOGY_CLAIMS, assess_dossier
from gardening.research.campaign_report import export_reports

TAXON = {
    "accepted_name": "Example planta",
    "taxonomic_authorship": "L.",
    "taxonomic_family": "Exampleaceae",
    "taxonomic_rank": "SPECIES",
    "taxonomic_status": "ACCEPTED",
}
TRAITS = {
    "growth_habit": "upright perennial",
    "leaf_arrangement": "alternate",
    "leaf_morphology": "lanceolate",
    "diagnostic_features": "six tepals",
    **{name: f"documented {name}" for name in MORPHOLOGY_CLAIMS
       if name not in {"growth_habit", "leaf_arrangement", "leaf_morphology", "diagnostic_features"}},
}
PROVIDERS = {
    "powo": ("Kew POWO", "https://powo.science.kew.org/taxon/1"),
    "eflora": ("E-Flora BC", "https://linnet.geog.ubc.ca/record/1"),
    "bcgov": ("BC Species and Ecosystems Explorer", "https://a100.gov.bc.ca/record/1"),
    "burke": ("Burke Herbarium", "https://burkeherbarium.org/record/1"),
    "osu": ("Oregon State Extension", "https://extension.oregonstate.edu/record/1"),
}


def _source(repo: Path, source_id: str, provider: str, claims: dict, taxon=TAXON) -> dict:
    publisher, url = PROVIDERS[provider]
    lines = ["Species profile", f"Publisher: {publisher}"]
    lines.extend(f"{name}: {value}" for name, value in taxon.items())
    lines.extend(f"{name}: {value}" for name, value in claims.items())
    path = repo / "snapshots" / f"{source_id}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "\n".join(lines).encode()
    path.write_bytes(raw)
    return {
        "source_id": source_id,
        "publisher": publisher,
        "title": f"Official profile {source_id}",
        "url": url,
        "snapshot_path": path.relative_to(repo).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "accessed_at": date.today().isoformat(),
        "publication_id": f"profile-{source_id}",
        "independent_source_group": provider,
        "source_lineage": [f"original-{provider}"],
        "independence_assessment": "Separate original synthetic fixture",
        "retrieval_method": "official_institution_record",
        "content_type": "text/plain; charset=utf-8",
        "http_status": 200,
        "final_url": url,
        "adapter": "quoted_evidence_v1",
        "record_locator": "Species profile",
        "_fixture_taxon": dict(taxon),
        "_fixture_claims": dict(claims),
    }


def _reference(repo: Path, index: int, view: str) -> dict:
    path = repo / "photos" / f"plant-{index}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.new("RGB", (32, 48), (index * 30, 60, 90)).save(path)
    return {
        "path": path.relative_to(repo).as_posix(),
        "source_url": f"https://www.inaturalist.org/observations/{100 + index}",
        "image_url": f"https://inaturalist-open-data.s3.amazonaws.com/photos/{index}/original.jpg",
        "creator": "Example Observer",
        "license": "CC0",
        "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "commercial_use": "permitted",
        "modifications_allowed": "permitted",
        "ai_input_permitted": True,
        "rights_basis": "CC0 license in hash-bound observation record",
        "identified_taxon": "Example planta",
        "view": view,
        "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        "file_format": "PNG",
        "image_dimensions": [32, 48],
        "source_category": "photograph",
        "provider_photo_id": 1000 + index,
        "identity_snapshot_path": f"snapshots/observation-{index}.json",
        "identity_snapshot_sha256": "",
    }


def _photo_snapshot(repo: Path, ref: dict, index: int) -> None:
    payload = {
        "results": [{
            "id": 100 + index,
            "quality_grade": "research",
            "taxon": {"id": 20, "name": "Example planta", "rank": "species"},
            "identifications": [
                {"current": True, "taxon": {"id": 20}, "user": {"id": 1}},
                {"current": True, "taxon": {"id": 20}, "user": {"id": 2}},
            ],
            "user": {"id": 1, "name": "Example Observer", "login": "observer"},
            "photos": [{
                "id": ref["provider_photo_id"],
                "license_code": "cc0",
                "url": ref["image_url"],
            }],
        }]
    }
    path = repo / ref["identity_snapshot_path"]
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, sort_keys=True).encode()
    path.write_bytes(raw)
    ref["identity_snapshot_sha256"] = hashlib.sha256(raw).hexdigest()


def _dossier(repo: Path, *, corroborated: bool = True) -> dict:
    claims = {**TAXON, **TRAITS, "safety": "No specific toxicity recorded", "ecology": "Cultivated; not assessed in wild"}
    kew_claims = {**TRAITS}
    sources = [
        _source(repo, "kew", "powo", kew_claims),
        _source(repo, "flora", "eflora", {**TRAITS, "ecology": claims["ecology"]}),
        _source(repo, "safety", "bcgov", {"safety": claims["safety"]}),
        _source(repo, "ecology-second", "burke", {"ecology": claims["ecology"]}),
        _source(repo, "safety-second", "osu", {"safety": claims["safety"]}),
    ]
    citations = {}
    for claim, value in claims.items():
        ids = []
        for source in sources:
            facts = source.get("_fixture_taxon", {}) if claim in TAXON else source.get("_fixture_claims", {})
            if claim in facts:
                observed = facts[claim]
                ids.append({
                    "source_id": source["source_id"],
                    "locator": claim,
                    "excerpt": f"{claim}: {observed}",
                    "observed_value": observed,
                })
        citations[claim] = {"value": value, "citations": ids}
    if not corroborated:
        for claim, assertion in citations.items():
            if claim == "ecology":
                continue
            assertion["citations"] = assertion["citations"][:1]
    refs = [_reference(repo, 1, "whole plant"), _reference(repo, 2, "leaf close-up")]
    for index, ref in enumerate(refs, 1):
        _photo_snapshot(repo, ref, index)
    return {
        "plant_key": "EXAMPLE_PLANTA",
        "display_name": "Example planta",
        "accepted_name": "Example planta",
        "assessment_schema_version": 1,
        "assessment_sources": sources,
        "assessment_claims": citations,
        "trait_applicability": {name: "documented" for name in MORPHOLOGY_CLAIMS},
        "diagnostic_traits": dict(TRAITS),
        "reference_images": refs,
        "taxonomic_authority": "Kew POWO and E-Flora BC",
    }


def _gbif_source(repo: Path) -> dict:
    record = {
        "key": 42,
        "datasetKey": "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c",
        "kingdom": "Plantae",
        "canonicalName": "Example planta",
        "scientificName": "Example planta L.",
        "authorship": "L.",
        "family": "Exampleaceae",
        "rank": "SPECIES",
        "taxonomicStatus": "ACCEPTED",
    }
    raw = json.dumps({"record": record}).encode()
    path = repo / "snapshots" / "gbif.json"
    path.write_bytes(raw)
    return {
        "source_id": "gbif-record",
        "publisher": "GBIF",
        "title": "GBIF Backbone taxon record",
        "url": "https://api.gbif.org/v1/species/42",
        "snapshot_path": path.relative_to(repo).as_posix(),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "accessed_at": date.today().isoformat(),
        "publication_id": "https://api.gbif.org/v1/species/42",
        "retrieval_method": "official_institution_record",
        "http_status": 200,
        "final_url": "https://api.gbif.org/v1/species/42",
        "content_type": "application/json",
        "adapter": "gbif_taxon_v1",
        "record_locator": "/record",
    }


def _row():
    return {"plant_id": "plant-example", "display_name": "Example planta",
            "category": "perennial", "subcategory": ""}


def test_tier_one_authorizes_illustration_with_independent_sources_and_cc0(tmp_path):
    evidence = _dossier(tmp_path)
    assessment = assess_dossier(evidence, tmp_path)
    assert assessment.classification == "tier_1"
    assert assessment.publication_eligible and assessment.illustration_eligible
    assert assessment.completeness == 1
    assert assessment.claim_corroboration["growth_habit"] == {
        "supporting_source_ids": ["flora", "kew"],
        "documented_independent_pair": True,
    }
    check = check_evidence(evidence, _row(), tmp_path)
    assert check.eligible
    assert check.assessment["classification"] == "tier_1"


def test_gbif_record_adapter_maps_only_exact_taxonomic_fields(tmp_path):
    evidence = _dossier(tmp_path)
    source = _gbif_source(tmp_path)
    evidence["assessment_sources"].append(source)
    for claim, assertion in evidence["assessment_claims"].items():
        if claim in TAXON:
            assertion["citations"].append({
                "source_id": source["source_id"],
                "locator": f"/taxon/{claim}",
            })
    assessment = assess_dossier(evidence, tmp_path)
    assert assessment.classification == "tier_1"
    assert assessment.supported_claims["accepted_name"] == "Example planta"
    assert source["source_id"] in {
        result["source_id"] for result in assessment.sources if result["accepted"]
    }


def test_tier_two_omits_unsupported_traits_and_remains_qualified(tmp_path):
    evidence = _dossier(tmp_path)
    evidence["assessment_claims"].pop("flower_colour")
    evidence["trait_applicability"]["flower_colour"] = "unknown"
    assessment = assess_dossier(evidence, tmp_path)
    assert assessment.classification == "tier_2"
    assert assessment.publication_eligible and assessment.illustration_eligible
    check = check_evidence(evidence, _row(), tmp_path)
    prompt = build_prompt(check.prompt_evidence, "perennial", "")["prompt"]
    assert "flower colour: document" not in prompt
    assert "lanceolate" in prompt


def test_single_source_claims_do_not_authorize_publication(tmp_path):
    evidence = _dossier(tmp_path, corroborated=False)
    assessment = assess_dossier(evidence, tmp_path)
    assert assessment.classification == "tier_3"
    assert not assessment.publication_eligible and not assessment.illustration_eligible
    assert "claim growth_habit lacks documented independent corroboration" in assessment.blockers
    assert not check_evidence(evidence, _row(), tmp_path).eligible


def test_publisher_difference_does_not_establish_independence(tmp_path):
    evidence = _dossier(tmp_path)
    flora = evidence["assessment_sources"][1]
    flora["source_lineage"] = list(evidence["assessment_sources"][0]["source_lineage"])
    assessment = assess_dossier(evidence, tmp_path)
    assert not assessment.publication_eligible
    assert "claim growth_habit lacks documented independent corroboration" in assessment.blockers
    assert not assessment.claim_corroboration["growth_habit"]["documented_independent_pair"]


def test_doi_aliases_and_citing_the_other_publication_do_not_corroborate(tmp_path):
    evidence = _dossier(tmp_path)
    kew, flora = evidence["assessment_sources"][:2]
    kew["source_lineage"] = ["doi:10.1234/Example"]
    flora["source_lineage"] = ["https://doi.org/10.1234/example"]
    assert not assess_dossier(evidence, tmp_path).claim_corroboration["growth_habit"][
        "documented_independent_pair"
    ]

    flora["source_lineage"] = [kew["publication_id"]]
    assert not assess_dossier(evidence, tmp_path).claim_corroboration["growth_habit"][
        "documented_independent_pair"
    ]

    flora["source_lineage"] = ["different-source"]
    kew["source_lineage"] = [flora["publication_id"]]
    assert not assess_dossier(evidence, tmp_path).claim_corroboration["growth_habit"][
        "documented_independent_pair"
    ]

    kew["source_lineage"] = ["different-kew-source"]
    flora["source_lineage"] = ["different-source"]
    kew["publication_id"] = "doi:10.1234/example"
    flora["publication_id"] = "https://dx.doi.org/10.1234/%45XAMPLE"
    assert not assess_dossier(evidence, tmp_path).claim_corroboration["growth_habit"][
        "documented_independent_pair"
    ]


def test_missing_lineage_or_same_publication_fails_corroboration(tmp_path):
    evidence = _dossier(tmp_path)
    flora = evidence["assessment_sources"][1]
    flora.pop("source_lineage")
    assert not assess_dossier(evidence, tmp_path).publication_eligible
    flora["source_lineage"] = ["original-eflora"]
    flora["publication_id"] = evidence["assessment_sources"][0]["publication_id"]
    assert not assess_dossier(evidence, tmp_path).publication_eligible


def test_conflicting_taxonomy_and_morphology_only_prompts_conflict_block(tmp_path):
    evidence = _dossier(tmp_path)
    evidence["assessment_sources"].append(
        _source(tmp_path, "flora-conflict", "eflora", {"growth_habit": "spreading annual"})
    )
    evidence["assessment_claims"]["growth_habit"]["citations"].append(
        {
            "source_id": "flora-conflict",
            "locator": "growth_habit",
            "excerpt": "growth_habit: spreading annual",
            "observed_value": "spreading annual",
        }
    )
    assessment = assess_dossier(evidence, tmp_path)
    assert assessment.classification == "tier_3"
    assert any("contradictory authoritative records for growth_habit" in item
               for item in assessment.blockers)


def test_photograph_provenance_and_rights_fail_closed(tmp_path):
    evidence = _dossier(tmp_path)
    evidence["reference_images"][0]["license"] = "CC BY-NC"
    assessment = assess_dossier(evidence, tmp_path)
    assert not assessment.illustration_eligible
    assert any("identity, licence, or AI-input rights need review" in item
               for item in assessment.image_issues)


def test_automated_eligibility_still_requires_human_art_and_rights_signoff(tmp_path):
    (tmp_path / "plant_registry.csv").write_text("plant_id,display_name\n")
    evidence = _dossier(tmp_path)
    evidence["_assessment"] = assess_dossier(evidence, tmp_path).as_dict()
    image = tmp_path / "EXAMPLE_PLANTA.png"
    Image.new("RGB", (32, 48), "white").save(image)
    checklist = {
        key: "pass"
        for key in (
            "growth_habit", "leaves", "stems", "flowers", "fruit_and_seed", "roots",
            "style", "identity", "overall_suitability", "art_direction_standard",
        )
    }
    metadata = {
        "schema_version": 1,
        "asset_id": "EXAMPLE_PLANTA",
        "file": image.name,
        "status": "human-reviewed-approved",
        "image_sha256": sha256_file(image),
        "evidence": evidence,
        "evidence_sha256": sha256_json(evidence),
        "review": {
            "reviewer": "Botanical Reviewer",
            "reviewed_at_utc": "2026-01-01",
            "notes": "Compared against cited evidence",
            "checklist": checklist,
        },
        "rights_review": {
            "publication_rights_cleared": True,
            "reviewer": "Rights Reviewer",
            "reviewed_at_utc": "2026-01-01",
            "basis": "Documented CC0 references",
        },
    }
    sidecar = image.with_suffix(".json")
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    sidecar.write_text(json.dumps(metadata))
    assert publication_problem(image) is None

    del metadata["review"]["checklist"]["art_direction_standard"]
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    sidecar.write_text(json.dumps(metadata))
    assert publication_problem(image) == "mandatory art-direction standard review required"

    metadata["review"]["checklist"]["art_direction_standard"] = "pass"
    del metadata["rights_review"]
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    sidecar.write_text(json.dumps(metadata))
    assert publication_problem(image) == "missing independent publication-rights review"


def test_duplicate_source_ids_invalidate_all_copies(tmp_path):
    evidence = _dossier(tmp_path)
    duplicate = dict(evidence["assessment_sources"][0])
    evidence["assessment_sources"].append(duplicate)
    assessment = assess_dossier(evidence, tmp_path)
    assert any("duplicated" in item for source in assessment.sources for item in source["problems"])


def test_campaign_report_counts_legacy_dossiers_outside_tier_three(tmp_path):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name,category,subcategory\n"
        "plant-example,Example planta,Example planta,perennial,\n"
    )
    report = export_reports(tmp_path)
    assert report["tier_3"] == 0
    assert report["legacy_review_required"] == 1
    assert "Legacy dossiers requiring the legacy review workflow: **1**." in (
        tmp_path / "reports" / "BOTANICAL_RESEARCH_CAMPAIGN.md"
    ).read_text()


def test_campaign_report_preserves_candidate_review_status(tmp_path):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name,category,subcategory\n"
        "plant-example,Example planta,Example planta,perennial,\n"
    )
    records = tmp_path / "research" / "candidate_records"
    records.mkdir(parents=True)
    (records / "plant-example.json").write_text(json.dumps({
        "candidate_sources": [
            {"title": "Inspected", "review_status": "page inspected; candidate only"},
            {"title": "Lead"},
        ],
    }))

    export_reports(tmp_path)
    report = (tmp_path / "research" / "plant_reports" / "plant-example.md").read_text()
    assert "| Inspected |  | candidate / page inspected; candidate only |" in report
    assert "| Lead |  | candidate / uninspected |" in report
