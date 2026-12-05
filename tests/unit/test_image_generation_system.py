from __future__ import annotations

import csv
import hashlib
import io
import json
import sys
from argparse import Namespace
from pathlib import Path

import pytest
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

import generate_illustrations as legacy  # noqa: E402
from gardening.illustrations import annotate, commands, manager, providers, quality  # noqa: E402
from gardening.illustrations.evidence import (  # noqa: E402
    REQUIRED_TRAITS,
    check_evidence,
    evidence_snapshot,
    load_evidence,
)
from gardening.illustrations.prompts import build_prompt  # noqa: E402
from gardening.illustrations.publication_gate import publication_problem, sha256_file  # noqa: E402

ROW = {
    "plant_id": "plant-test",
    "display_name": "Test Plant",
    "category": "vegetable",
    "subcategory": "",
}


def png(size=(1536, 2304), seed=0) -> bytes:
    image = Image.new("RGB", size, (240, 230, 210))
    draw = ImageDraw.Draw(image)
    for i in range(60):
        draw.ellipse(
            [300 + i * 10 + seed * 7, 400 + i * 20, 500 + i * 10, 700 + i * 20],
            outline=(40, 90, 40),
            width=3,
        )
    buffer = io.BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()


@pytest.fixture()
def repo(tmp_path):
    (tmp_path / "refs").mkdir()
    (tmp_path / "botanical_evidence").mkdir()
    for i in (1, 2):
        Image.new("RGB", (64, 64), (i * 40, 90, 30)).save(tmp_path / "refs" / f"r{i}.png")
    claim_names = list(REQUIRED_TRAITS)
    reviews = {
        "status": "approved",
        "reviewer": "Fixture Reviewer",
        "date": "2024-01-01",
        "scope": "source_claims",
        "notes": "Synthetic test approval.",
    }
    sources = []
    for index, (source_id, publisher_id) in enumerate((("source-a", "publisher-a"),
                                                        ("source-b", "publisher-b")), 1):
        sources.append({
            "source_id": source_id,
            "title": f"Reference {index}",
            "publisher": f"Publisher {index}",
            "publisher_id": publisher_id,
            "source_category": "institutional",
            "source_type": "institutional species profile",
            "supports": "fixture morphology",
            "excerpt": "Synthetic supporting excerpt for tests.",
            "locator": "Morphology section",
            "retrieval_method": "synthetic fixture",
            "availability_status": "available",
            "independence_key": publisher_id,
            "independence_assessment": "independent publisher for test fixture",
            "url": f"https://{publisher_id}.example.org/profile",
            "review_status": "human-reviewed-approved",
            "review": {**reviews, "reviewer": "Fixture Reviewer"},
            "claims": claim_names,
            "accessed_at": "2024-01-01",
            "published_at": "unavailable",
            "source_sha256": hashlib.sha256(source_id.encode()).hexdigest(),
            "http_status": 200,
        })
    references = []
    for i, view in ((1, "whole plant"), (2, "leaf close-up")):
        image_path = tmp_path / "refs" / f"r{i}.png"
        references.append({
            "path": f"refs/r{i}.png",
            "source_url": f"https://example.org/reference/{i}",
            "source_category": "botanical photograph",
            "image_url": f"https://example.org/image/{i}.png",
            "creator": "Fixture Photographer",
            "license": "CC0",
            "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "view": view,
            "identified_taxon": "Testus plantus",
            "identification_authority": "Fixture Reviewer",
            "verified_reference": True,
            "commercial_use": "permitted",
            "modifications_allowed": "permitted",
            "ai_input_permitted": True,
            "rights_basis": "Synthetic test fixture.",
            "file_format": "PNG",
            "image_dimensions": [64, 64],
            "downloaded_at": "2024-01-01",
            "collection_or_observation_date": "unavailable",
            "geographic_location": "unavailable",
            "sha256": sha256_file(image_path),
            "identity_review": {
                "status": "approved", "reviewer": "Fixture Reviewer", "date": "2024-01-01",
                "scope": "image_identity", "notes": "Synthetic test approval.",
            },
            "rights_review": {
                "status": "approved", "reviewer": "Fixture Reviewer", "date": "2024-01-01",
                "scope": "image_rights", "notes": "Synthetic test approval.",
            },
        })
    evidence = {
        "plant_key": "TEST_PLANT",
        "display_name": "Test Plant",
        "accepted_name": "Testus plantus",
        "taxon_verified": True,
        "taxonomic_authority": "L.",
        "taxonomic_rank": "SPECIES",
        "taxonomic_status": "ACCEPTED",
        "taxonomic_authorship": "L.",
        "taxonomic_family": "Fixtureaceae",
        "taxonomic_genus": "Testus",
        "taxonomic_species": "plantus",
        "taxonomic_synonyms": [],
        "taxonomic_record_url": "https://example.org/taxon/testus-plantus",
        "taxonomic_accessed_at": "2024-01-01",
        "taxonomy_conflict_resolution": "No conflict in this synthetic fixture.",
        "cultivar_or_group": "",
        "diagnostic_traits": {
            name: {
                "growth_habit": "upright annual",
                "leaf_arrangement": "alternate",
                "leaf_morphology": "lobed",
                "diagnostic_features": "fixture only",
            }.get(name, f"Verified fixture description for {name}.")
            for name in claim_names
        },
        "reference_images": references,
        "sources": sources,
        "claim_support": {trait: ["source-a", "source-b"] for trait in claim_names},
        "candidate_sources": [],
        "human_verification": {
            "status": "approved",
            "scope": "taxonomy_and_morphology",
            "reviewer": "Fixture Reviewer",
            "date": "2024-01-01",
            "notes": "Synthetic test approval.",
        },
    }
    (tmp_path / "botanical_evidence" / "TEST_PLANT.json").write_text(json.dumps(evidence))
    with (tmp_path / "plant_registry.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(ROW))
        writer.writeheader()
        writer.writerow(ROW)
    return tmp_path


class FakeClient:
    def __init__(self, failures=0):
        self.calls = 0
        self.failures = failures

    class _Images:
        def __init__(self, outer):
            self.outer = outer

        def _respond(self, **kwargs):
            import base64

            self.outer.calls += 1
            if self.outer.calls <= self.outer.failures:
                error = RuntimeError("busy")
                error.status_code = 429
                raise error
            data = base64.b64encode(png(seed=self.outer.calls)).decode()
            return Namespace(data=[Namespace(b64_json=data)], usage=None)

        generate = _respond
        edit = _respond

    @property
    def images(self):
        return self._Images(self)


def adapter(client):
    return providers.OpenAIAdapter("gpt-image-2.5-sunburst", client)


def test_unknown_and_deprecated_models_are_rejected_not_downgraded():
    with pytest.raises(providers.ProviderError, match="Unknown openai model"):
        providers.spec_for("openai", "gpt-image-9")
    with pytest.raises(providers.ProviderError, match="deprecated"):
        providers.validate_model("openai", "gpt-image-1")
    with pytest.raises(providers.ProviderError, match="not in the live"):
        providers.validate_model("openai", "gpt-image-2.5-flare", lambda: ["other"])


def test_request_validation_follows_documented_limits():
    spec = providers.spec_for("openai", "gpt-image-2.5-sunburst")
    providers.check_request(spec, providers.GenerationRequest("p", size="1536x2304"))
    for bad in ("1000x1500", "4096x2048", "256x256", "100x2000"):
        with pytest.raises(providers.ProviderError):
            providers.check_request(spec, providers.GenerationRequest("p", size=bad))
    with pytest.raises(providers.ProviderError, match="documents portrait tiers"):
        providers.check_request(
            providers.spec_for("gemini", "gemini-2.5-flash-image"),
            providers.GenerationRequest("p", size="4K"),
        )
    with pytest.raises(providers.ProviderError, match="at most"):
        providers.check_request(
            providers.spec_for("gemini", "gemini-2.5-flash-image"),
            providers.GenerationRequest("p", [Path("a")] * 4, size="1K"),
        )
    comfy = providers.spec_for("comfyui", "workflow")
    providers.check_request(comfy, providers.GenerationRequest("p", size="1536x2304"))
    for bad in ("1024x1600", "1536x2304x1", "3072x2048", "7000x10500"):
        with pytest.raises(providers.ProviderError):
            providers.check_request(comfy, providers.GenerationRequest("p", size=bad))


def test_comfyui_workflow_uploads_evidence_and_substitutes_prompt_seed_and_image(
    tmp_path, monkeypatch
):
    reference = tmp_path / "evidence.png"
    Image.new("RGB", (64, 64), (20, 90, 30)).save(reference)
    workflow = tmp_path / "workflow.json"
    workflow.write_text(
        json.dumps(
            {
                "1": {"class_type": "CLIPTextEncode", "inputs": {"text": "__PROMPT__"}},
                "2": {"class_type": "KSampler", "inputs": {"seed": "__SEED__"}},
                "3": {"class_type": "LoadImage", "inputs": {"image": "__REFERENCE_1__"}},
                "4": {
                    "class_type": "EmptyLatentImage",
                    "inputs": {"width": "__WIDTH__", "height": "__HEIGHT__"},
                },
            }
        )
    )
    adapter = providers.ComfyUIAdapter(workflow)
    response_png = png()
    submitted = {}

    def request(path, payload=None, *, data=None, headers=None):
        if path == "/upload/image":
            assert "multipart/form-data" in headers["Content-Type"]
            assert reference.read_bytes() in data
            return json.dumps({"name": "reference.png", "subfolder": "gardening/test"}).encode()
        if path == "/prompt":
            submitted.update(payload["prompt"])
            return b'{"prompt_id":"run-1"}'
        if path == "/history/run-1":
            return b'{"run-1":{"outputs":{"4":{"images":[{"filename":"candidate.png","type":"output"}]}}}}'
        if path.startswith("/view?"):
            return response_png
        raise AssertionError(path)

    monkeypatch.setattr(adapter, "_request", request)
    result = adapter.generate(
        providers.GenerationRequest("reviewed botanical prompt", [reference], seed=27)
    )
    assert result.image == response_png
    assert submitted["1"]["inputs"]["text"] == "reviewed botanical prompt"
    assert submitted["2"]["inputs"]["seed"] == 27
    assert submitted["3"]["inputs"]["image"] == "gardening/test/reference.png"
    assert submitted["4"]["inputs"]["width"] == 1536
    assert submitted["4"]["inputs"]["height"] == 2304
    assert result.parameters["seed"] == 27


def test_comfyui_rejects_workflow_that_ignores_evidence_images(tmp_path):
    workflow = tmp_path / "workflow.json"
    workflow.write_text(
        '{"1":{"inputs":{"text":"__PROMPT__","seed":"__SEED__",'
        '"width":"__WIDTH__","height":"__HEIGHT__"}}}'
    )
    reference = tmp_path / "reference.png"
    Image.new("RGB", (4, 4)).save(reference)
    adapter = providers.ComfyUIAdapter(workflow)
    with pytest.raises(providers.ProviderError, match="every supplied reference"):
        adapter.generate(providers.GenerationRequest("prompt", [reference]))


def test_comfyui_restricts_credentials_and_remote_http(tmp_path):
    workflow = tmp_path / "workflow.json"
    workflow.write_text("{}")
    with pytest.raises(providers.ProviderError, match="HTTPS"):
        providers.ComfyUIAdapter(workflow, server="http://comfy.example.org:8188")
    with pytest.raises(providers.ProviderError, match="without credentials"):
        providers.ComfyUIAdapter(workflow, server="https://user:pass@comfy.example.org")


class ProcessingAdapter:
    provider = "comfyui"
    model = "workflow"

    def __init__(self, output, workflow):
        self.output = output
        self.workflow = workflow
        self.request = None

    def generate(self, request):
        self.request = request
        return providers.GenerationResult(
            self.output,
            self.provider,
            self.model,
            {"workflow": self.workflow.name, "seed": 12},
        )


def pending_source(repo, row, name="source"):
    check = load_evidence(repo, row)
    path = repo / manager.PENDING / "TEST_PLANT" / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(png(size=(120, 180)))
    metadata = {
        "schema_version": 1,
        "asset_id": check.key,
        "plant_id": row["plant_id"],
        "display_name": row["display_name"],
        "file": path.name,
        "status": "pending-human-review",
        "image_sha256": sha256_file(path),
        "evidence": check.evidence,
        **evidence_snapshot(check),
        "art_direction": {
            "style_id": "edwardian-watercolour",
            "style_version": "1.0.0",
        },
        "stages": {"human_review": "pending"},
        "editing_history": [],
        "upscaling_history": [],
        "processing_history": [],
    }
    path.with_suffix(".json").write_text(json.dumps(metadata))
    return path


def test_refinement_and_upscale_create_lineaged_candidates_without_overwriting(repo, tmp_path):
    source = pending_source(repo, ROW)
    source_bytes = source.read_bytes()
    workflow = tmp_path / "workflow.json"
    workflow.write_text('{"prompt":"__PROMPT__","seed":"__SEED__"}')

    refine_adapter = ProcessingAdapter(png(size=(120, 180), seed=3), workflow)
    refined = manager.transform_candidate(
        repo,
        ROW,
        "source",
        "source-refined",
        refine_adapter,
        operation="refinement",
        size="1536x2304",
        instructions="Improve line clarity without changing leaf shape.",
    )
    refined_metadata = json.loads(refined.with_suffix(".json").read_text())
    assert source.read_bytes() == source_bytes
    assert refined_metadata["parent_candidate"]["file"] == source.name
    assert refined_metadata["stages"]["refinement"] == "completed"
    assert refined_metadata["editing_history"][0]["instructions"].startswith("Improve line")
    assert len(refine_adapter.request.references) == 3
    assert refine_adapter.request.references[0] == source

    upscale_adapter = ProcessingAdapter(png(size=(240, 360), seed=4), workflow)
    upscaled = manager.transform_candidate(
        repo,
        ROW,
        "source",
        "source-upscaled",
        upscale_adapter,
        operation="upscaling",
        size="1536x2304",
    )
    upscale_metadata = json.loads(upscaled.with_suffix(".json").read_text())
    assert upscale_metadata["stages"]["upscaling"] == "completed"
    assert upscale_metadata["upscaling_history"][0]["output_image_sha256"]
    assert upscale_metadata["processing_history"][0]["workflow_sha256"]


def test_upscale_rejects_non_enlarged_result_without_creating_candidate(repo, tmp_path):
    pending_source(repo, ROW)
    workflow = tmp_path / "workflow.json"
    workflow.write_text("{}")
    adapter = ProcessingAdapter(png(size=(120, 180)), workflow)
    with pytest.raises(ValueError, match="not larger"):
        manager.transform_candidate(
            repo,
            ROW,
            "source",
            "failed-upscale",
            adapter,
            operation="upscaling",
            size="1536x2304",
        )
    assert not (repo / manager.PENDING / "TEST_PLANT" / "failed-upscale.png").exists()


def test_missing_credentials_and_redaction(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(providers.ProviderError, match="OPENAI_API_KEY is not set"):
        providers.OpenAIAdapter("gpt-image-2.5-sunburst").generate(providers.GenerationRequest("p"))
    monkeypatch.setenv("OPENAI_API_KEY", "sk-secretsecretsecret")
    assert "sk-secret" not in providers.redact("failed with sk-secretsecretsecret here")


def test_retries_transient_errors_then_succeeds(monkeypatch):
    monkeypatch.setattr(providers.time, "sleep", lambda _: None)
    client = FakeClient(failures=2)
    result = adapter(client).generate(providers.GenerationRequest("p"))
    assert client.calls == 3 and result.provider == "openai"


def test_evidence_gate_blocks_incomplete_and_unauthorised_references(repo):
    assert load_evidence(repo, ROW).eligible
    data = json.loads((repo / "botanical_evidence" / "TEST_PLANT.json").read_text())
    data["reference_images"][0]["ai_input_permitted"] = False
    data["sources"][1]["independence_key"] = "publisher-a"
    data["taxon_verified"] = False
    problems = check_evidence(data, ROW, repo).problems
    assert any("AI input" in p for p in problems)
    assert any("independently reviewed production publishers" in p for p in problems)
    assert any("taxon not verified" in p for p in problems)


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda data: (data.update(sources=[]), data.update(candidate_sources=[
            {"url": "https://search.example.org/result", "review_status": "candidate"}
        ])), "fewer than two independently reviewed production publishers"),
        (lambda data: data["human_verification"].update(reviewer="GitHub Actions Bot"),
         "explicit named-human"),
        (lambda data: data["sources"][0].update(locator=""), "missing locator"),
        (lambda data: data["reference_images"][0].update(license_url=""), "lacks provenance"),
        (lambda data: data["reference_images"][0].update(ai_input_permitted=None), "AI input"),
        (lambda data: data["reference_images"][0].update(path="historical_artwork/old.png"),
         "historical artwork"),
        (lambda data: data["diagnostic_traits"].update(leaf_arrangement=""), "leaf_arrangement"),
        (lambda data: data.update(taxonomic_rank="FAMILY"), "not a resolved species"),
        (lambda data: data["sources"][1].update(independence_key="publisher-a"),
         "independently reviewed production publishers"),
        (lambda data: data["sources"][1].update(
            source_sha256=data["sources"][0]["source_sha256"]
        ), "mirrors are not independent"),
        (lambda data: data["sources"][0].update(source_type="search engine result"),
         "discovery metadata"),
    ],
)
def test_hardened_gate_rejects_candidate_or_incomplete_evidence(repo, mutate, expected):
    evidence = json.loads((repo / "botanical_evidence" / "TEST_PLANT.json").read_text())
    mutate(evidence)
    problems = check_evidence(evidence, ROW, repo).problems
    assert any(expected in problem for problem in problems)


def test_candidate_source_cannot_claim_production_approval(repo):
    evidence = json.loads((repo / "botanical_evidence" / "TEST_PLANT.json").read_text())
    evidence["candidate_sources"] = [{"review_status": "human-reviewed-approved"}]
    assert any("cannot be marked" in problem
               for problem in check_evidence(evidence, ROW, repo).problems)


def test_failed_research_request_never_creates_production_source(repo, monkeypatch):
    from gardening.research import campaign

    before = json.loads((repo / "botanical_evidence" / "TEST_PLANT.json").read_text())

    class FailedClient:
        def __init__(self, *args, **kwargs):
            pass

        def get(self, url, *, provider, accept="application/json"):
            return {"provider": provider, "request_url": url, "status": None,
                    "error_class": "dns_error", "error": "DNS unavailable"}

    monkeypatch.setattr(campaign, "ResearchClient", FailedClient)
    result = campaign.run_campaign(repo, mode="single", plant_id="plant-test", batch_size=10)
    after = json.loads((repo / "botanical_evidence" / "TEST_PLANT.json").read_text())
    record = json.loads((repo / "research" / "candidate_records" / "plant-test.json").read_text())
    assert result["failed_requests"]
    assert after == before
    assert record["candidate_only"] is True
    assert record["production_sources_modified"] is False
    assert record["human_verification"] == "not_performed"
    assert record["providers"]["GBIF"]["error_class"] == "dns_error"


def test_prompt_contains_only_documented_traits_and_is_reproducible(repo):
    evidence = load_evidence(repo, ROW).evidence
    first = build_prompt(evidence, "vegetable", "")
    assert first == build_prompt(evidence, "vegetable", "")
    assert "upright annual" in first["prompt"] and "flower structure" in first["prompt"]
    assert "no lettering" in first["sections"]["F_output"]
    assert set(first["sections"]) == {
        "0_priority",
        "A_subject_identity",
        "B_morphology",
        "B2_stage_and_uncertainty",
        "B3_reference_interpretation",
        "C_composition",
        "D_technique",
        "E_accuracy",
        "F_output",
    }
    assert first["art_direction"]["style_id"] == "edwardian-watercolour"
    assert first["art_direction"]["configuration_sha256"]
    assert "HISTORICAL STYLE: Edwardian botanical watercolour" in first["prompt"]
    assert "known variation or uncertainty" not in first["prompt"]


def test_styles_change_prompt_and_candidate_identity(repo, monkeypatch):
    evidence = load_evidence(repo, ROW).evidence
    watercolour = build_prompt(evidence, "vegetable", "", style_id="edwardian-watercolour")
    engraving = build_prompt(evidence, "vegetable", "", style_id="victorian-engraving")
    assert watercolour["prompt_sha256"] != engraving["prompt_sha256"]
    assert watercolour["art_direction"]["style_id"] != engraving["art_direction"]["style_id"]

    client = FakeClient()
    tally = manager.generate_candidates(
        repo,
        [ROW],
        adapter(client),
        count=1,
        size="1536x2304",
        style_id="victorian-engraving",
        log=lambda _: None,
    )
    assert tally["generated"] == 1
    sidecar = next((repo / manager.PENDING / "TEST_PLANT").glob("*.json"))
    metadata = json.loads(sidecar.read_text())
    assert "victorian-engraving" in metadata["file"]
    assert metadata["art_direction"]["style_id"] == "victorian-engraving"
    assert metadata["art_direction"]["configuration_sha256"]


def test_style_reference_requires_rights_and_records_separate_provenance(repo, tmp_path):
    style = tmp_path / "style.png"
    Image.new("RGB", (64, 64), (230, 220, 200)).save(style)
    rights = {
        "schema_version": 1,
        "file": style.name,
        "image_sha256": sha256_file(style),
        "creator": "Fixture owner",
        "license": "Owner permission",
        "permission_basis": "Written permission for style conditioning",
        "rights_verified_by": "Fixture reviewer",
        "rights_verified_at": "2026-01-01",
        "ai_input_permitted": True,
        "visual_scope": "style-only",
    }
    manifest = style.with_suffix(style.suffix + ".style.json")
    manifest.write_text(json.dumps(rights))
    client = FakeClient()
    tally = manager.generate_candidates(
        repo,
        [ROW],
        adapter(client),
        size="1536x2304",
        style_reference=style,
        log=lambda _: None,
    )
    assert tally["generated"] == 1
    metadata = json.loads(next((repo / manager.PENDING / "TEST_PLANT").glob("*.json")).read_text())
    assert metadata["style_reference_sha256"] == rights["image_sha256"]
    assert metadata["style_reference_rights"]["visual_scope"] == "style-only"
    assert "never botanical evidence" in metadata["prompt"]

    rights["ai_input_permitted"] = False
    manifest.write_text(json.dumps(rights))
    with pytest.raises(ValueError, match="permit AI input"):
        manager.generate_candidates(
            repo,
            [ROW],
            adapter(FakeClient()),
            size="1536x2304",
            style_reference=style,
            log=lambda _: None,
        )


def test_batch_generates_resumes_and_never_touches_approved(repo, monkeypatch):
    monkeypatch.setattr(providers.time, "sleep", lambda _: None)
    client = FakeClient()
    tally = manager.generate_candidates(
        repo, [ROW], adapter(client), count=2, size="1536x2304", log=lambda _: None
    )
    assert tally["generated"] == 2 and client.calls == 2
    again = manager.generate_candidates(
        repo, [ROW], adapter(client), count=2, size="1536x2304", log=lambda _: None
    )
    assert again["generated"] == 0 and again["skipped_existing"] == 2 and client.calls == 2
    sidecars = list((repo / manager.PENDING / "TEST_PLANT").glob("*.json"))
    meta = json.loads(sidecars[0].read_text())
    assert (
        meta["status"] == "pending-human-review"
        and meta["automated_inspection"]["checks"]["meets_print_target"]
    )
    assert meta["stages"]["human_review"] == "pending"
    assert manager.plant_status(repo, ROW)[0] == "BOTANICAL_REVIEW_REQUIRED"
    (repo / manager.APPROVED).mkdir(parents=True)
    (repo / manager.APPROVED / "TEST_PLANT.png").write_bytes(b"x")
    blocked = manager.generate_candidates(
        repo, [ROW], adapter(client), size="1536x2304", count=1, log=lambda _: None
    )
    assert blocked["skipped_existing"] >= 1 and client.calls == 2


def test_batch_reports_failures_and_blocks_missing_evidence(repo, monkeypatch):
    monkeypatch.setattr(providers.time, "sleep", lambda _: None)
    failing = FakeClient(failures=99)
    tally = manager.generate_candidates(
        repo, [ROW], adapter(failing), size="1536x2304", count=1, log=lambda _: None
    )
    assert tally["failed"] == 1 and not list((repo / manager.PENDING).glob("*/*.png"))
    (repo / "botanical_evidence" / "TEST_PLANT.json").unlink()
    assert (
        manager.generate_candidates(
            repo, [ROW], adapter(FakeClient()), size="1536x2304", log=lambda _: None
        )["blocked"]
        == 1
    )


def test_candidate_approval_is_bound_to_bytes_and_requires_human_checklist(repo, tmp_path):
    manager.generate_candidates(
        repo, [ROW], adapter(FakeClient()), size="1536x2304", log=lambda _: None
    )
    name = next((repo / manager.PENDING / "TEST_PLANT").glob("*.png")).stem
    checklist = tmp_path / "check.json"
    checklist.write_text(json.dumps({k: "pass" for k in legacy.REVIEW_FIELDS}))
    args = Namespace(
        candidate=name,
        pending_dir=manager.PENDING,
        evidence_dir="botanical_evidence",
        checklist=checklist,
        reviewer="Fixture Reviewer",
        notes="reviewed against refs",
        output_dir=manager.APPROVED,
        rights_reviewer="Rights reviewer",
        rights_basis="Fixture rights",
    )
    legacy.approve(args, repo, ROW)
    approved = repo / manager.APPROVED / "TEST_PLANT.png"
    assert publication_problem(approved) is None
    approved.write_bytes(approved.read_bytes() + b"0")
    assert publication_problem(approved) == "image changed after review"


def test_reject_preserves_candidate_and_requires_reason(repo):
    manager.generate_candidates(
        repo, [ROW], adapter(FakeClient()), size="1536x2304", log=lambda _: None
    )
    name = next((repo / manager.PENDING / "TEST_PLANT").glob("*.png")).stem
    with pytest.raises(ValueError):
        manager.reject_candidate(repo, "TEST_PLANT", name, "R", " ")
    moved = manager.reject_candidate(repo, "TEST_PLANT", name, "R", "extra petals")
    assert (
        moved.is_file()
        and json.loads(moved.with_suffix(".json").read_text())["status"] == "rejected"
    )
    assert not list((repo / manager.PENDING / "TEST_PLANT").glob("*.png"))


def test_scoring_rejects_on_critical_flag_regardless_of_score():
    scores = {k: 5 for k in quality.WEIGHTS}
    assert quality.score_candidate(scores)["decision"] == "PRIORITISE_FOR_REVIEW"
    assert quality.score_candidate(scores, {"wrong_species": True})["decision"] == "REJECT"
    with pytest.raises(ValueError):
        quality.score_candidate({"botanical_identity": 5})
    bad_scores = {key: 4 for key in quality.WEIGHTS}
    bad_scores["print_quality"] = float("nan")
    with pytest.raises(ValueError, match="between 0 and 5"):
        quality.score_candidate(bad_scores)


def test_inspection_flags_small_blank_and_duplicate_images(tmp_path):
    good = tmp_path / "g.png"
    good.write_bytes(png())
    report = quality.inspect_image(good)
    assert report["checks"]["meets_print_target"] and report["checks"]["format_png"]
    small = tmp_path / "s.png"
    Image.new("RGB", (400, 600), (240, 230, 210)).save(small)
    assert not quality.inspect_image(small)["checks"]["meets_print_target"]
    assert not quality.inspect_image(small)["checks"]["sharpness_ok"]
    other = quality.inspect_image(good, {"first.png": int(report["dhash"], 16)})
    assert other["checks"]["near_duplicates"] == ["first.png"]
    tiny = small.with_name("tiny.png")
    Image.new("RGB", (4, 4), (240, 230, 210)).save(tiny)
    with pytest.raises(ValueError, match="at least 5x5"):
        quality.inspect_image(tiny)


def test_quality_commands_write_inspection_and_contact_sheet_reports(tmp_path, capsys):
    candidate, reference = tmp_path / "candidate.png", tmp_path / "reference.png"
    candidate.write_bytes(png(size=(120, 180)))
    reference.write_bytes(png(size=(120, 180), seed=1))
    report = tmp_path / "reports" / "inspection.json"
    assert commands._inspect(Namespace(image=candidate, output=report)) == 0
    data = json.loads(report.read_text())
    assert data["native_dimensions"] == [120, 180]
    sheet = tmp_path / "reports" / "comparison.png"
    args = Namespace(candidate=candidate, output=sheet, reference=[reference], height=180)
    assert commands._compare(args) == 0 and sheet.is_file()
    assert "comparison.png" in capsys.readouterr().out
    with pytest.raises(ValueError, match="positive integer"):
        quality.comparison_sheet(candidate, [reference], tmp_path / "bad.png", height=0)


def test_annotation_is_deterministic_and_validates(tmp_path):
    master = tmp_path / "m.png"
    master.write_bytes(png())
    spec = {
        "scientific_name": "Testus plantus",
        "common_name": "Test",
        "family": "Testaceae",
        "callouts": [
            {"label": "Lobed leaf", "anchor": [0.3, 0.3]},
            {"label": "Stem", "anchor": [0.7, 0.6]},
        ],
    }
    a, b = tmp_path / "a.png", tmp_path / "b.png"
    annotate.annotate(master, spec, a)
    annotate.annotate(master, spec, b)
    assert a.read_bytes() == b.read_bytes() and Image.open(a).width > 1536
    assert master.read_bytes() == png()
    for bad in (
        {
            "callouts": [{"label": "x", "anchor": [2, 0]}],
            "scientific_name": "s",
            "common_name": "c",
        },
        {
            "scientific_name": "s",
            "common_name": "c",
            "scale_bar": {"label": "1 cm", "fraction_of_width": 0.1},
        },
    ):
        with pytest.raises(annotate.AnnotationError):
            annotate.annotate(master, bad, tmp_path / "bad.png")


def test_exploratory_drafts_are_labelled_separate_and_not_approvable(repo, tmp_path):
    row = {**ROW, "display_name": "Unverified Thing", "latin_name": "Nonexistus herba"}
    client = FakeClient()
    tally = manager.generate_exploratory(
        repo, [row], adapter(client), size="1536x2304", log=lambda _: None
    )
    assert tally["generated"] == 1
    sidecar = next((repo / manager.EXPLORATORY).rglob("*.json"))
    meta = json.loads(sidecar.read_text())
    assert (
        meta["status"] == "exploratory-unverified-not-approvable"
        and "Nonexistus herba" in meta["prompt"]
    )
    assert not (repo / manager.PENDING).exists()
    again = manager.generate_exploratory(
        repo, [row], adapter(client), size="1536x2304", log=lambda _: None
    )
    assert again["skipped_existing"] == 1 and client.calls == 1
