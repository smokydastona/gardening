from __future__ import annotations

import csv
import hashlib
import io
import json
import re
import urllib.error
from pathlib import Path

import pytest
import yaml
from PIL import Image, ImageDraw

from gardening.illustrations import (
    acquisition,
    artifact_guard,
    audit,
    benchmark,
    manager,
    model_manifest,
    providers,
    quality,
    reference_library,
)
from gardening.illustrations.evidence import REQUIRED_TRAITS, template_for
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.publication_gate import publication_problem, sha256_file, sha256_json

ROOT = Path(__file__).resolve().parents[2]
WORKFLOWS = ROOT / ".github" / "workflows"


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def png_bytes(size=(64, 96), color=(200, 180, 150), **save) -> bytes:
    buffer = io.BytesIO()
    Image.new("RGB", size, color).save(buffer, "PNG", **save)
    return buffer.getvalue()


# ---------------------------------------------------------------- quality


def test_inspection_flags_alpha_missing_dpi_and_reads_text(tmp_path):
    image = Image.new("RGBA", (400, 600), (240, 230, 210, 255))
    path = tmp_path / "a.png"
    image.save(path)
    checks = quality.inspect_image(path)["checks"]
    assert checks["no_alpha_channel"] is False
    assert checks["dpi_300"] is False
    assert "no_text_detected" not in checks  # OCR not requested: reported as not assessed
    assert "unwanted lettering (OCR not run)" in quality.inspect_image(path)["not_assessed"]
    assert {"no_alpha_channel", "dpi_300"} <= set(
        quality.mechanical_failures(quality.inspect_image(path))
    )


def test_ocr_detects_accidental_lettering_and_watermark_terms(tmp_path):
    image = Image.new("RGB", (900, 1350), (240, 230, 210))
    draw = ImageDraw.Draw(image)
    try:
        from PIL import ImageFont

        font = ImageFont.load_default(size=90)
    except TypeError:  # very old Pillow
        font = None
    draw.text((40, 500), "SHUTTERSTOCK", fill=(20, 20, 20), font=font)
    path = tmp_path / "text.png"
    image.save(path, dpi=(300, 300))
    scan = quality.detect_text(path)
    if not scan["ran"]:
        pytest.skip("OCR engine unavailable")
    assert scan["hits"], "large black lettering must be found"
    assert "shutterstock" in scan["watermark_hits"]
    report = quality.inspect_image(path, ocr=True)
    assert report["checks"]["no_text_detected"] is False
    assert report["checks"]["no_watermark_terms"] is False


def test_jpeg_origin_blockiness_is_detected(tmp_path):
    source = Image.effect_noise((512, 512), 60).convert("RGB")
    buffer = io.BytesIO()
    source.save(buffer, "JPEG", quality=5)
    buffer.seek(0)
    jpeg = Image.open(buffer).convert("L")
    assert quality.blockiness(jpeg) > quality.blockiness(
        Image.effect_noise((512, 512), 60).convert("L")
    )


def test_normalise_master_sets_300_dpi_without_changing_pixels(tmp_path):
    path = tmp_path / "m.png"
    Image.effect_noise((128, 192), 40).convert("RGB").save(path)
    before = Image.open(path).convert("RGB").tobytes()
    manager.normalise_master(path)
    with Image.open(path) as image:
        assert round(image.info["dpi"][0]) == 300
        assert image.convert("RGB").tobytes() == before


# ------------------------------------------------------ reproducibility


def test_seed_is_deterministic_and_changes_with_inputs():
    a = manager.derive_seed("IRIS", "abc", 1)
    assert a == manager.derive_seed("IRIS", "abc", 1)
    assert a != manager.derive_seed("IRIS", "abd", 1)
    assert a != manager.derive_seed("IRIS", "abc", 2)
    assert 0 <= a < 2**31


def test_candidate_name_distinguishes_workflow_and_input_fingerprint(tmp_path):
    one, two = tmp_path / "one.json", tmp_path / "two.json"
    one.write_text('{"a": 1}')
    two.write_text('{"a": 2}')
    names = {
        manager.candidate_name(providers.ComfyUIAdapter(w), "4.0", 1, "1536x2304", "high", "s", fp)
        for w in (one, two)
        for fp in ("aaaaaaaa", "bbbbbbbb")
    }
    assert len(names) == 4


# --------------------------------------------------------------- prompts

EVIDENCE = {
    "display_name": "Test Plant",
    "accepted_name": "Testus plantus",
    "taxonomic_authority": "L.",
    "cultivar_or_group": "",
    "diagnostic_traits": {
        "growth_habit": "small tree",
        "leaf_arrangement": "alternate",
        "leaf_morphology": "lobed",
        "diagnostic_features": "fixture",
        "known_variation_or_uncertainty": "flower colour varies white to pink",
    },
    "reference_images": [{"view": "whole plant"}, {"view": "leaf close-up"}],
}


@pytest.mark.parametrize(
    "style", ["edwardian-watercolour", "victorian-engraving", "edwardian-field-journal"]
)
def test_prompt_states_priority_uncertainty_and_reference_use_for_every_style(style):
    prompt = build_prompt(EVIDENCE, "shrub-tree", "", style_id=style)
    text = prompt["prompt"]
    assert (
        "BOTANICAL EVIDENCE > SPECIES IDENTITY > MORPHOLOGY > COMPOSITION > HISTORICAL STYLE > DECORATIVE TREATMENT"
        in text
    )
    assert "flower colour varies white to pink" in text
    assert "leaf close-up, whole plant" in text
    assert prompt["art_direction"]["style_id"] == style
    assert prompt == build_prompt(EVIDENCE, "shrub-tree", "", style_id=style)


def test_templates_are_category_specific_and_use_only_verified_evidence():
    assert template_for("shrub-tree", "", EVIDENCE) == "tree"
    shrub = {
        **EVIDENCE,
        "diagnostic_traits": {**EVIDENCE["diagnostic_traits"], "growth_habit": "deciduous shrub"},
    }
    assert template_for("shrub-tree", "", shrub) == "shrub"
    assert (
        template_for(
            "ornamental",
            "",
            {"display_name": "Ferns", "accepted_name": "", "diagnostic_traits": {}},
        )
        == "fern"
    )
    assert (
        template_for(
            "ornamental", "", {"display_name": "Ornamental Grasses", "diagnostic_traits": {}}
        )
        == "grass"
    )
    fern = build_prompt({**EVIDENCE, "display_name": "Ferns"}, "ornamental", "")
    assert "draw none" in fern["sections"]["C_composition"]
    assert template_for("vegetable", "") == "vegetable"


# ---------------------------------------------------------- model manifest


def good_manifest(workflow_path: Path, workflow: dict) -> dict:
    return {
        "schema_version": 1,
        "allowed_node_classes": ["CheckpointLoaderSimple", "KSampler"],
        "workflows": {
            workflow_path.name: {"version": "1", "sha256": sha(workflow_path.read_bytes())}
        },
        "models": {
            "m.safetensors": {
                "kind": "checkpoint",
                "version": "1",
                "sha256": "a" * 64,
                "weights_licence": "OpenRAIL++-M",
                "weights_licence_url": "https://example.org/l",
                "source_url": "https://example.org/m",
                "weights_licence_verified": True,
                "ai_illustration_use_permitted": True,
                "licence_reviewed_by": "Fixture Owner",
                "licence_reviewed_on": "2026-01-01",
            }
        },
    }


def test_model_manifest_accepts_verified_and_rejects_everything_else(tmp_path):
    workflow = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "m.safetensors"}}
    }
    path = tmp_path / "w.json"
    path.write_text(json.dumps(workflow))
    manifest = good_manifest(path, workflow)
    assert model_manifest.check_workflow(workflow, path, manifest) == []
    assert (
        model_manifest.provenance(workflow, path, manifest)["models"]["m.safetensors"]["sha256"]
        == "a" * 64
    )

    manifest["models"]["m.safetensors"]["weights_licence_verified"] = False
    assert any(
        "licence not verified" in p for p in model_manifest.check_workflow(workflow, path, manifest)
    )
    manifest = good_manifest(path, workflow)
    manifest["models"]["m.safetensors"]["sha256"] = "UNRECORDED"
    assert any("sha256" in p for p in model_manifest.check_workflow(workflow, path, manifest))
    manifest = good_manifest(path, workflow)
    workflow["2"] = {"class_type": "SomeCustomNode", "inputs": {}}
    assert any("allowlist" in p for p in model_manifest.check_workflow(workflow, path, manifest))
    del workflow["2"]
    path.write_text(json.dumps({**workflow, "x": {"class_type": "KSampler", "inputs": {}}}))
    assert any(
        "checksum differs" in p for p in model_manifest.check_workflow(workflow, path, manifest)
    )
    manifest["models"].clear()
    assert any(
        "not in the manifest" in p for p in model_manifest.check_workflow(workflow, path, manifest)
    )


def test_model_files_are_hashed_against_the_manifest(tmp_path):
    workflow = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "m.safetensors"}}
    }
    (tmp_path / "checkpoints").mkdir()
    weights = tmp_path / "checkpoints" / "m.safetensors"
    weights.write_bytes(b"weights")
    manifest = {"models": {"m.safetensors": {"sha256": sha(b"weights")}}}
    assert model_manifest.verify_model_files(workflow, manifest, tmp_path) == []
    weights.write_bytes(b"tampered")
    assert "checksum differs" in model_manifest.verify_model_files(workflow, manifest, tmp_path)[0]
    weights.unlink()
    assert "not found" in model_manifest.verify_model_files(workflow, manifest, tmp_path)[0]


def test_shipped_manifest_is_consistent_but_deliberately_not_runnable():
    manifest = model_manifest.load_manifest(ROOT / "comfyui" / "model_manifest.json")
    workflow_path = ROOT / "comfyui" / "workflows" / "botanical_sdxl_img2img_2ref_v1.json"
    problems = model_manifest.check_workflow(
        json.loads(workflow_path.read_text()), workflow_path, manifest
    )
    assert problems and all(p.startswith("model ") for p in problems), (
        problems
    )  # only the unverified checkpoint blocks it
    assert manifest["workflows"][workflow_path.name]["sha256"] == sha(workflow_path.read_bytes())


def test_comfyui_adapter_refuses_unverified_manifest_before_any_network_call(tmp_path):
    workflow = {
        "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "m.safetensors"}},
        "2": {
            "class_type": "KSampler",
            "inputs": {"seed": "__SEED__", "w": "__WIDTH__", "h": "__HEIGHT__", "t": "__PROMPT__"},
        },
    }
    path = tmp_path / "w.json"
    path.write_text(json.dumps(workflow))
    manifest = good_manifest(path, workflow)
    manifest["models"]["m.safetensors"]["weights_licence_verified"] = False
    manifest_path = tmp_path / "manifest.json"
    manifest_path.write_text(json.dumps(manifest))
    adapter = providers.ComfyUIAdapter(path, manifest=manifest_path)
    calls = []
    adapter._request = lambda *a, **k: calls.append(a) or b"{}"  # type: ignore[method-assign]
    with pytest.raises(providers.ProviderError, match="model manifest check failed"):
        adapter.generate(providers.GenerationRequest("p"))
    assert calls == []


def test_comfyui_is_a_known_default_model():
    assert providers.recommended("comfyui") == "workflow"


# -------------------------------------------------------------- acquisition


def commons_payload(license_name="CC0", artist="<a href='x'>Jane Doe</a>"):
    return {
        "query": {
            "pages": {
                "1": {
                    "title": "File:Iris.jpg",
                    "imageinfo": [
                        {
                            "url": "https://upload.wikimedia.org/wikipedia/commons/a/ab/Iris.png",
                            "descriptionurl": "https://commons.wikimedia.org/wiki/File:Iris.png",
                            "width": 64,
                            "height": 96,
                            "sha1": "x",
                            "extmetadata": {
                                "LicenseShortName": {"value": license_name},
                                "Artist": {"value": artist},
                            },
                        }
                    ],
                }
            }
        }
    }


@pytest.mark.parametrize(
    ("licence", "ai_input"),
    [
        ("CC0", "permitted"),
        ("Public domain", "permitted"),
        ("PD-old-100", "permitted"),
        ("CC BY 4.0", "unverified"),
        ("CC BY-SA 3.0", "unverified"),
        ("CC BY-NC 4.0", "not-permitted"),
        ("CC BY-ND 2.0", "not-permitted"),
        ("", "unverified"),
    ],
)
def test_licence_classification_never_grants_ai_permission_to_cc_by(licence, ai_input):
    assert acquisition.classify_licence(licence)["ai_input"] == ai_input


def test_acquire_stores_original_bytes_queues_for_review_and_never_verifies(tmp_path):
    record = acquisition.parse_imageinfo(commons_payload())[0]
    assert record["creator"] == "Jane Doe"
    data = png_bytes()
    fetches = []
    fetch = lambda url: fetches.append(url) or data  # noqa: E731
    first = acquisition.acquire(tmp_path, "Iris", record, fetch, view="whole plant")
    assert first["status"] == "queued" and first["verified_reference"] is False
    assert first["review_status"].startswith("needs-")
    assert (tmp_path / first["path"]).read_bytes() == data
    assert first["sha256"] == sha(data)
    assert acquisition.acquire(tmp_path, "Iris", record, fetch)["status"] == "already-queued"
    other = {**record, "download_url": "https://upload.wikimedia.org/other.png"}
    assert acquisition.acquire(tmp_path, "Rose", other, fetch)["status"] == "duplicate-bytes"
    assert len(acquisition.load_queue(tmp_path)) == 1


def test_acquire_records_cc_by_as_unverified_for_ai_input(tmp_path):
    record = acquisition.parse_imageinfo(commons_payload("CC BY 4.0"))[0]
    entry = acquisition.acquire(tmp_path, "Iris", record, lambda url: png_bytes())
    assert entry["ai_input_permitted"] is False


def test_fetching_refuses_other_hosts_retries_with_backoff_and_caches(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="only https Wikimedia"):
        acquisition.http_fetch("http://evil.example.org/x.png")
    with pytest.raises(ValueError):
        acquisition.http_fetch("https://commons.wikimedia.org.evil.example/x")
    attempts, naps = [], []

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self, n):
            return b"ok"

    def flaky(request, timeout):
        attempts.append(1)
        if len(attempts) < 3:
            raise urllib.error.HTTPError(request.full_url, 429, "slow", {"Retry-After": "7"}, None)
        return Response()

    monkeypatch.setattr(acquisition.urllib.request, "urlopen", flaky)
    assert acquisition.http_fetch("https://commons.wikimedia.org/x", sleep=naps.append) == b"ok"
    assert naps == [7.0, 7.0]
    calls = []
    cached = acquisition.cached_fetch(tmp_path, lambda url: calls.append(url) or b"data")
    assert (
        cached("https://commons.wikimedia.org/y")
        == cached("https://commons.wikimedia.org/y")
        == b"data"
    )
    assert len(calls) == 1


# ---------------------------------------------------------- reference library


def library(tmp_path, **overrides):
    folder = tmp_path / reference_library.DIRECTORY
    folder.mkdir(parents=True)
    data = png_bytes()
    (folder / "plate.png").write_bytes(data)
    record = {
        "id": "h1",
        "file": "plate.png",
        "purpose": "historical-style",
        "source_url": "https://example.org/p",
        "creator": "A. Artist",
        "publication": "Botanical Magazine",
        "approximate_date": "1905",
        "copyright_status": "public domain",
        "licence": "Public domain",
        "ai_input_permitted": True,
        "downloaded_at": "2026-01-02",
        "sha256": sha(data),
        "intended_purpose": "palette study",
        "rights_verified_by": "Reviewer",
    }
    record.update(overrides)
    manifest = tmp_path / reference_library.MANIFEST
    manifest.parent.mkdir(parents=True, exist_ok=True)
    manifest.write_text(json.dumps({"schema_version": 1, "records": [record]}))
    return record


def test_reference_library_accepts_complete_rights_record(tmp_path):
    library(tmp_path)
    assert reference_library.validate_library(tmp_path) == []


@pytest.mark.parametrize(
    ("override", "expected"),
    [
        ({"purpose": "botanical-anatomy"}, "never anatomy evidence"),
        ({"ai_input_permitted": False}, "AI-input permission"),
        ({"sha256": "0" * 64}, "sha256 differs"),
        ({"licence": "CC BY 4.0"}, "permission_basis"),
        ({"creator": ""}, "creator missing"),
        ({"file": "../escape.png"}, "not found"),
    ],
)
def test_reference_library_rejects_incomplete_or_misused_records(tmp_path, override, expected):
    library(tmp_path, **override)
    assert any(expected in p for p in reference_library.validate_library(tmp_path))


def test_shipped_reference_library_is_valid_and_honestly_empty():
    assert reference_library.validate_library(ROOT) == []
    assert json.loads((ROOT / reference_library.MANIFEST).read_text())["records"] == []


# ------------------------------------------------------------ artifact guard


def candidate_artifact(root: Path, status="pending-human-review"):
    folder = root / "pending_review" / "IRIS"
    folder.mkdir(parents=True)
    image = folder / "c.png"
    image.write_bytes(png_bytes())
    folder.joinpath("c.json").write_text(
        json.dumps({"status": status, "image_sha256": sha256_file(image)})
    )
    return image


def test_artifact_guard_accepts_pending_candidates(tmp_path):
    candidate_artifact(tmp_path)
    (tmp_path / "reports").mkdir()
    (tmp_path / "reports" / "journal.jsonl").write_text("{}\n")
    assert artifact_guard.verify_artifact(tmp_path) == []


@pytest.mark.parametrize(
    "attack", ["approved_status", "tampered", "foreign_dir", "script", "symlink", "review_block"]
)
def test_artifact_guard_rejects_substitution_and_escape_attempts(tmp_path, attack):
    image = candidate_artifact(tmp_path)
    sidecar = image.with_suffix(".json")
    if attack == "approved_status":
        sidecar.write_text(
            json.dumps({"status": "human-reviewed-approved", "image_sha256": sha256_file(image)})
        )
    elif attack == "tampered":
        image.write_bytes(png_bytes(color=(1, 2, 3)))
    elif attack == "foreign_dir":
        (tmp_path / "approved").mkdir()
        (tmp_path / "approved" / "IRIS.png").write_bytes(b"x")
    elif attack == "script":
        (tmp_path / "reports").mkdir()
        (tmp_path / "reports" / "run.sh").write_text("curl evil")
    elif attack == "symlink":
        (tmp_path / "reports").mkdir()
        (tmp_path / "reports" / "link.md").symlink_to("/etc/passwd")
    elif attack == "review_block":
        sidecar.write_text(
            json.dumps(
                {"status": "pending-human-review", "image_sha256": sha256_file(image), "review": {}}
            )
        )
    assert artifact_guard.verify_artifact(tmp_path)


# ------------------------------------------------------------ publication


def approved_sidecar(tmp_path, **checklist_changes):
    image = tmp_path / "IRIS.png"
    image.write_bytes(png_bytes())
    evidence = {"plant_key": "IRIS", "taxon_verified": True}
    checklist = {
        k: "pass"
        for k in (
            "growth_habit",
            "leaves",
            "stems",
            "flowers",
            "fruit_and_seed",
            "roots",
            "style",
            "identity",
            "overall_suitability",
            "art_direction_standard",
        )
    }
    checklist.update(checklist_changes)
    from gardening.illustrations.publication_gate import approval_metadata_sha256, sha256_json

    metadata = {
        "schema_version": 1,
        "asset_id": "IRIS",
        "file": "IRIS.png",
        "status": "human-reviewed-approved",
        "image_sha256": sha256_file(image),
        "evidence": evidence,
        "evidence_sha256": sha256_json(evidence),
        "review": {
            "reviewer": "R",
            "reviewed_at_utc": "2026-01-01",
            "notes": "n",
            "checklist": checklist,
        },
        "rights_review": {
            "publication_rights_cleared": True,
            "reviewer": "R",
            "reviewed_at_utc": "2026-01-01",
            "basis": "Fixture rights",
        },
    }
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    image.with_suffix(".json").write_text(json.dumps(metadata))
    return image


def test_publication_requires_identity_and_overall_suitability(tmp_path):
    assert publication_problem(approved_sidecar(tmp_path)) is None
    assert publication_problem(approved_sidecar(tmp_path, roots="not-depicted")) is None
    for field in ("identity", "overall_suitability", "style"):
        assert publication_problem(approved_sidecar(tmp_path, **{field: "fail"}))
        assert publication_problem(approved_sidecar(tmp_path, **{field: "not-depicted"}))
    assert publication_problem(
        approved_sidecar(tmp_path, flowers="fail")
    )  # one critical error rejects


def test_publication_requires_explicit_master_standard_review(tmp_path):
    from gardening.illustrations.publication_gate import approval_metadata_sha256

    image = approved_sidecar(tmp_path)
    sidecar = image.with_suffix(".json")
    metadata = json.loads(sidecar.read_text())
    del metadata["review"]["checklist"]["art_direction_standard"]
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    sidecar.write_text(json.dumps(metadata))
    assert publication_problem(image) == "mandatory art-direction standard review required"
    assert publication_problem(approved_sidecar(tmp_path, art_direction_standard="fail")) == (
        "mandatory art-direction standard review required"
    )


def test_changed_image_invalidates_approval(tmp_path):
    image = approved_sidecar(tmp_path)
    image.write_bytes(png_bytes(color=(9, 9, 9)))
    assert "changed after review" in publication_problem(image)


def test_changed_approval_metadata_invalidates_approval(tmp_path):
    image = approved_sidecar(tmp_path)
    sidecar = image.with_suffix(".json")
    metadata = json.loads(sidecar.read_text())
    metadata["review"]["notes"] = "Changed after review"
    sidecar.write_text(json.dumps(metadata))
    assert "approval metadata changed" in publication_problem(image)


def test_missing_rights_review_is_not_publication_eligible(tmp_path):
    from gardening.illustrations.publication_gate import approval_metadata_sha256

    image = approved_sidecar(tmp_path)
    sidecar = image.with_suffix(".json")
    metadata = json.loads(sidecar.read_text())
    del metadata["rights_review"]
    metadata["approval_metadata_sha256"] = approval_metadata_sha256(metadata)
    sidecar.write_text(json.dumps(metadata))
    assert publication_problem(image) == "missing independent publication-rights review"


# ------------------------------------------------------------------ audits


def test_evidence_report_covers_all_137_plants_and_authorises_none_without_evidence(tmp_path):
    rows = audit.evidence_report(ROOT, write=False)
    assert len(rows) == 137
    assert all(
        r["eligible_for_generation"] == "no" for r in rows
    )  # no dossier has been human-verified


def test_library_audit_reports_without_changing_assets():
    before = sorted(p.name for p in (ROOT / "plant_illustrations").glob("*.png"))
    rows = audit.library_audit(ROOT, write=False)
    assert len(rows) == 137
    assert all(r["status"] != "PUBLICATION_ELIGIBLE" for r in rows)
    assert before == sorted(p.name for p in (ROOT / "plant_illustrations").glob("*.png"))


def test_candidate_audit_flags_missing_sidecar_tampering_and_never_approves(tmp_path):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,category,subcategory\nplant-iris,Iris,flower,perennial\n"
    )
    folder = tmp_path / manager.PENDING / "IRIS"
    folder.mkdir(parents=True)
    Image.effect_noise((200, 300), 80).convert("RGB").save(folder / "orphan.png")
    results = audit.candidate_audit(tmp_path, sheets=False)
    assert results[0]["requires_botanical_review"] is True and results[0]["approved"] is False
    assert any("sidecar" in p for p in results[0]["problems"])
    assert "meets_print_target" in results[0]["mechanical_failures"]
    assert (tmp_path / audit.CANDIDATE_JSON).is_file()


def test_benchmark_covers_ten_forms_and_invents_no_scores():
    rows = benchmark.run_benchmark(ROOT)
    assert len({r["form"] for r in rows}) == 10
    for row in rows:
        assert row["candidates"] == 0 and row["status"].startswith("NOT_RUN")
        assert all(row[f] == "NOT_RUN" for f in benchmark.SCORE_FIELDS)


def test_benchmark_reads_human_scores_only_from_the_scores_file(tmp_path):
    import shutil

    shutil.copy(ROOT / "plant_registry.csv", tmp_path / "plant_registry.csv")
    folder = tmp_path / manager.PENDING / "IRIS"
    folder.mkdir(parents=True)
    image = folder / "c.png"
    image.write_bytes(png_bytes())
    iris = next(r for r in benchmark.read_registry(tmp_path) if r["display_name"] == "Iris")
    (folder / "c.json").write_text(
        json.dumps(
            {
                "plant_id": iris["plant_id"],
                "file": image.name,
                "status": "pending-human-review",
                "image_sha256": sha256_file(image),
                "evidence": {"fixture": "evidence"},
                "evidence_sha256": sha256_json({"fixture": "evidence"}),
                "backend": "comfyui",
                "model": "workflow",
                "provider_parameters": {"workflow_sha256": "ab" * 32},
                "art_direction": {"style_id": "s"},
                "automated_inspection": {"native_dimensions": [1536, 2304]},
                "mechanical_failures": [],
            }
        )
    )
    rows = [r for r in benchmark.run_benchmark(tmp_path) if r["display_name"] == "Iris"]
    assert rows[0]["candidates"] == 1 and rows[0]["botanical_fidelity"] == "NOT_SCORED"
    scores = tmp_path / benchmark.SCORES_CSV
    scores.parent.mkdir(parents=True, exist_ok=True)
    with scores.open("w", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            [
                "plant_id",
                "run_group",
                "candidate_set_sha256",
                "reviewer",
                "reviewed_at_utc",
                *benchmark.SCORE_FIELDS,
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "plant_id": rows[0]["plant_id"],
                "run_group": rows[0]["run_group"],
                "candidate_set_sha256": rows[0]["candidate_set_sha256"],
                "reviewer": "Example reviewer",
                "reviewed_at_utc": "2025-01-01T12:00:00Z",
                **{f: "4" for f in benchmark.SCORE_FIELDS},
            }
        )
    assert [r for r in benchmark.run_benchmark(tmp_path) if r["display_name"] == "Iris"][0][
        "botanical_fidelity"
    ] == "4"
    (folder / "c.json").write_text((folder / "c.json").read_text() + "\n")
    stale = [r for r in benchmark.run_benchmark(tmp_path) if r["display_name"] == "Iris"][0]
    assert stale["botanical_fidelity"] == "NOT_SCORED"
    assert "stale" in stale["status"]
    image.write_bytes(png_bytes(color=(1, 2, 3)))
    with pytest.raises(ValueError, match="invalid benchmark candidate"):
        benchmark.run_benchmark(tmp_path)
    (folder / "c.json").unlink()
    with pytest.raises(ValueError, match="missing its sidecar"):
        benchmark.run_benchmark(tmp_path)


@pytest.mark.parametrize(
    "overrides",
    [
        {"reviewer": ""},
        {"reviewed_at_utc": ""},
        {"reviewed_at_utc": "2025-01-01T12:00:00"},
        {"candidate_set_sha256": "old"},
        {"botanical_fidelity": ""},
    ],
)
def test_benchmark_rejects_unbound_or_incomplete_scoring(overrides):
    row = {
        "reviewer": "Example reviewer",
        "reviewed_at_utc": "2025-01-01T12:00:00Z",
        "candidate_set_sha256": "current",
        "botanical_fidelity": "4",
        **overrides,
    }
    assert not benchmark._review_matches(row, "current")


# --------------------------------------------------------- GitHub Actions


def load(name: str) -> dict:
    data = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    data["on"] = data.pop(True, data.get("on"))  # YAML 1.1 parses the key "on" as True
    return data


ALL = sorted(p.name for p in WORKFLOWS.glob("*.yml"))
REQUIRED = [
    "validate-botanical-evidence.yml",
    "generate-botanical-illustrations.yml",
    "generate-comfyui-illustrations.yml",
    "audit-illustration-candidates.yml",
    "audit-illustration-library.yml",
    "build-encyclopedia.yml",
]


def test_required_workflows_exist():
    assert set(REQUIRED) <= set(ALL)


@pytest.mark.parametrize("name", ALL)
def test_every_action_is_pinned_to_a_commit_and_pull_request_target_is_never_used(name):
    text = (WORKFLOWS / name).read_text()
    for match in re.finditer(r"uses:\s*(\S+)", text):
        assert re.search(r"@[0-9a-f]{40}$", match.group(1)), (
            f"{name}: {match.group(1)} is not pinned"
        )
    assert "pull_request_target" not in text
    wf = load(name)
    assert "permissions" in wf or all("permissions" in job for job in wf["jobs"].values())


@pytest.mark.parametrize("name", ALL)
def test_jobs_that_see_secrets_or_run_generation_never_hold_write_permission(name):
    for job_name, job in load(name)["jobs"].items():
        text = json.dumps(job)
        runs_generation = "illustrations batch" in text
        sees_secrets = "secrets." in text
        if runs_generation or sees_secrets:
            assert (job.get("permissions") or {}).get("contents") != "write", f"{name}:{job_name}"
            checkout = [
                s for s in job["steps"] if str(s.get("uses", "")).startswith("actions/checkout")
            ]
            assert all(s.get("with", {}).get("persist-credentials") is False for s in checkout), (
                f"{name}:{job_name}"
            )
        if "git push" in text:
            assert "secrets." not in text and "illustrations batch" not in text, (
                f"{name}:{job_name}"
            )
            assert (
                "verify-artifact" in text
                or "verify-historical" in text
            ), f"{name}:{job_name} publishes without verifying the artifact"


def test_research_relay_stages_artifacts_without_repository_write():
    wf = load("research-relay.yml")
    assert wf["permissions"]["contents"] == "read"
    assert all((job.get("permissions") or {}).get("contents") != "write" for job in wf["jobs"].values())
    text = json.dumps(wf["jobs"])
    assert "upload-artifact" in text
    assert "git push" not in text


def test_free_generation_defaults_to_dry_run_and_gates_on_evidence_first():
    wf = load("generate-botanical-illustrations.yml")
    assert wf["on"]["workflow_dispatch"]["inputs"]["dry_run"]["default"] is True
    text = (WORKFLOWS / "generate-botanical-illustrations.yml").read_text()
    assert text.index("validate-evidence") < text.index("illustrations batch")
    assert "secrets." not in text and "OPENAI_API_KEY" not in text and "GEMINI_API_KEY" not in text
    assert "--model-manifest comfyui/model_manifest.json" in text


def test_gpu_workflow_is_protected_and_restricted():
    wf = load("generate-comfyui-illustrations.yml")
    job = wf["jobs"]["generate"]
    assert job["environment"] == "illustration-gpu"
    assert job["runs-on"]["group"] == "illustration-gpu-trusted"
    assert "self-hosted" in job["runs-on"]["labels"]
    assert job["permissions"] == {"contents": "read"}
    assert "refs/heads/main" in job["if"]
    assert wf["on"]["workflow_dispatch"]["inputs"]["dry_run"]["default"] is True
    assert "workflow_path" not in json.dumps(wf)
    assert "timeout-minutes" in job
    assert "--model-manifest" in json.dumps(job)
    assert (
        wf["jobs"]["publish"]["runs-on"] == "ubuntu-latest"
    )  # publishing never runs on the GPU host
    assert "pull_request" not in wf["on"]


def test_audit_workflows_are_read_only_and_never_approve():
    for name in (
        "audit-illustration-candidates.yml",
        "audit-illustration-library.yml",
        "validate-botanical-evidence.yml",
    ):
        wf = load(name)
        assert wf["permissions"] == {"contents": "read"}
        text = (WORKFLOWS / name).read_text()
        assert (
            "git push" not in text
            and "illustrations approve" not in text
            and "generate_illustrations.py approve" not in text
        )


def test_encyclopedia_build_runs_illustration_gates():
    text = (WORKFLOWS / "build-encyclopedia.yml").read_text()
    for command in (
        "illustrations validate-evidence",
        "illustrations references validate",
        "illustrations audit-library",
    ):
        assert command in text


def test_dry_run_cli_reports_manifest_blockers_without_provider_calls(capsys):
    from gardening.cli import main

    code = main(
        [
            "--repo",
            str(ROOT),
            "illustrations",
            "batch",
            "--provider",
            "comfyui",
            "--workflow",
            str(ROOT / "comfyui/workflows/botanical_sdxl_img2img_2ref_v1.json"),
            "--model-manifest",
            str(ROOT / "comfyui/model_manifest.json"),
            "--dry-run",
            "--plant",
            "plant-iris",
        ]
    )
    out = capsys.readouterr().out
    assert code == 2 and "weights licence not verified" in out


# --- historical (British Library) candidate acquisition -------------------------------------
def _png_bytes(colour=(200, 190, 170)):
    buffer = io.BytesIO()
    Image.new("RGB", (64, 96), colour).save(buffer, format="PNG")
    return buffer.getvalue()


def _repo_with_library(tmp_path):
    from gardening.illustrations import reference_library as lib

    manifest = tmp_path / lib.MANIFEST
    manifest.parent.mkdir(parents=True)
    manifest.write_text('{"schema_version": 1, "records": []}')
    (tmp_path / lib.DIRECTORY).mkdir(parents=True)
    return tmp_path


def test_historical_search_parses_gradio_stream_and_rejects_errors():
    from gardening.illustrations import historical_acquisition as ha

    rows = [
        {"asset_id": "a1", "full": "https://huggingface.co/x.png", "year": 1870, "title": "Flora"}
    ]
    stream = (
        "event: generating\ndata: []\n\nevent: complete\ndata: "
        + json.dumps([json.dumps(rows)])
        + "\n"
    )
    assert ha.parse_results(stream)[0]["asset_id"] == "a1"
    with pytest.raises(ValueError):
        ha.parse_results("event: error\ndata: boom\n")
    with pytest.raises(ValueError):
        ha.parse_results("event: complete\ndata: [[]]\n")


def test_historical_fetch_refuses_foreign_hosts():
    from gardening.illustrations import historical_acquisition as ha

    for url in (
        "http://huggingface.co/x",
        "https://evil.example.org/x.png",
        "https://huggingface.co.evil.org/x",
    ):
        with pytest.raises(ValueError):
            ha.http_fetch(url)


def test_historical_candidates_are_unverified_deduplicated_and_promotion_needs_a_person(tmp_path):
    from gardening.illustrations import historical_acquisition as ha
    from gardening.illustrations import reference_library as lib

    repo = _repo_with_library(tmp_path)
    rows = [
        {"asset_id": "a1", "full": "https://huggingface.co/a.png", "year": 1870, "title": "Flora"},
        {"asset_id": "a2", "full": "https://huggingface.co/b.png"},
    ]
    out = ha.acquire(repo, rows, "botanical", lambda url: _png_bytes())
    assert [o["status"] for o in out] == ["queued", "duplicate-bytes"]
    record = ha.load_candidates(repo)[0]
    assert record["rights_verified_by"] == "" and record["subject_checked"] is False
    assert (
        ha.acquire(repo, rows[:1], "botanical", lambda url: _png_bytes())[0]["status"]
        == "already-queued"
    )
    with pytest.raises(ValueError):
        ha.promote(repo, record["id"], "  ")
    ha.promote(repo, record["id"], "A. Reviewer")
    assert lib.validate_library(repo) == []
    assert ha.load_candidates(repo) == []


def test_historical_artifact_guard_rejects_tampering_and_verification_claims(tmp_path):
    from gardening.illustrations import historical_acquisition as ha

    repo = _repo_with_library(tmp_path / "src")
    ha.acquire(
        repo,
        [{"asset_id": "a1", "full": "https://huggingface.co/a.png"}],
        "q",
        lambda url: _png_bytes(),
    )
    (repo / "plant_illustrations/manifests/historical_reference_library.json").unlink()
    assert ha.verify_artifact(repo) == []
    image = next((repo / ha.UNVERIFIED).iterdir())
    image.write_bytes(_png_bytes((1, 2, 3)))
    assert any("sha256" in p for p in ha.verify_artifact(repo))
    image.write_bytes(_png_bytes())
    (repo / ha.UNVERIFIED / "extra.sh").write_text("x")
    assert any("unexpected" in p for p in ha.verify_artifact(repo))
    (repo / ha.UNVERIFIED / "extra.sh").unlink()
    data = json.loads((repo / ha.CANDIDATES).read_text())
    data[0]["rights_verified_by"] = "bot"
    (repo / ha.CANDIDATES).write_text(json.dumps(data))
    assert any("verification claim" in p for p in ha.verify_artifact(repo))


# --- reference catalogue and evidence audit extras --------------------------------------------
def _catalogue_repo(tmp_path):
    from gardening.illustrations import historical_acquisition as ha

    repo = _repo_with_library(tmp_path)
    ha.acquire(
        repo,
        [
            {
                "asset_id": "a1",
                "full": "https://huggingface.co/a.png",
                "year": 1870,
                "title": "Flora",
            }
        ],
        "q",
        lambda url: _png_bytes(),
    )
    return repo, ha


def test_catalogue_separates_verification_and_searches(tmp_path):
    from gardening.illustrations import reference_catalogue as cat

    repo, ha = _catalogue_repo(tmp_path)
    entries = cat.write_catalogue(repo)
    assert (
        len(entries) == 1
        and entries[0]["verification"].startswith("UNVERIFIED")
        and entries[0]["ai_input_permitted"] is False
    )
    assert (repo / cat.OUT_HTML).is_file() and (repo / cat.OUT_CSV).is_file()
    assert (
        cat.search(entries, verified=True) == []
        and len(cat.search(entries, "flora", period="187")) == 1
    )
    assert cat.search(entries, min_width=1000) == []
    page = (repo / cat.OUT_HTML).read_text()
    assert "never</b> evidence of a plant's anatomy" in page and "innerHTML" not in page


def test_catalogue_export_excludes_unverified_by_default_and_checks_hashes(tmp_path):
    import zipfile

    from gardening.illustrations import reference_catalogue as cat

    repo, ha = _catalogue_repo(tmp_path)
    cid = ha.load_candidates(repo)[0]["id"]
    out = tmp_path / "x.zip"
    assert cat.export_zip(repo, [cid], out)["skipped_unverified"] == [cid]
    assert cat.export_zip(repo, [cid], out, include_unverified=True)["exported"] == [cid]
    with zipfile.ZipFile(out) as z:
        assert {"provenance.json", "provenance.csv", "README.txt"} <= set(z.namelist())
    with pytest.raises(ValueError):
        cat.export_zip(repo, ["nope"], out)
    next((repo / ha.UNVERIFIED).iterdir()).write_bytes(_png_bytes((9, 9, 9)))
    with pytest.raises(ValueError):
        cat.export_zip(repo, [cid], out, include_unverified=True)


def test_source_link_check_rejects_non_https_and_reports_status(tmp_path, monkeypatch):
    from gardening.illustrations import audit

    monkeypatch.setattr(
        audit,
        "source_links",
        lambda repo: [
            {"plant_id": "A", "url": "http://x.org/a", "supports": "t"},
            {"plant_id": "B", "url": "https://x.org/b", "supports": "t"},
            {"plant_id": "C", "url": "https://x.org/c", "supports": "t"},
        ],
    )
    (tmp_path / "reports").mkdir()
    codes = {"https://x.org/b": 200, "https://x.org/c": 404}
    result = audit.check_source_links(tmp_path, head=codes.__getitem__)
    assert [r["status"] for r in result] == ["rejected", "ok", "broken"]


def test_evidence_json_report_keeps_all_registry_plants_and_verifies_none():
    root = Path(__file__).resolve().parents[2]
    report = json.loads((root / "reports/BOTANICAL_EVIDENCE_VALIDATION.json").read_text())
    assert report["summary"]["plants"] == 137 == report["summary"]["unique_plant_ids"]
    assert report["summary"]["eligible_for_generation"] == 0


# --- stop-safe single-plant pilot --------------------------------------------------------------
def _pilot_repo(tmp_path, **changes):
    from gardening.illustrations import pilot

    (tmp_path / "botanical_evidence").mkdir()
    (tmp_path / "refs").mkdir()
    for i in (1, 2):
        Image.new("RGB", (64, 64), (i * 40, 90, 30)).save(tmp_path / "refs" / f"r{i}.png")
    row = {
        "plant_id": pilot.PILOT_PLANT_ID,
        "display_name": "Bleeding Heart",
        "category": "native",
        "subcategory": "",
        "latin_name": "Dicentra formosa",
        "family": "Papaveraceae",
    }
    with (tmp_path / "plant_registry.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(row))
        writer.writeheader()
        writer.writerow(row)
    evidence = {
        "plant_key": "BLEEDING_HEART",
        "display_name": "Bleeding Heart",
        "accepted_name": "Dicentra formosa",
        "taxon_verified": True,
        "taxonomic_authority": "POWO",
        "taxonomic_rank": "SPECIES",
        "taxonomic_status": "ACCEPTED",
        "taxonomic_authorship": "(Haw.) Walp.",
        "taxonomic_family": "Papaveraceae",
        "taxonomic_genus": "Dicentra",
        "taxonomic_species": "formosa",
        "taxonomic_synonyms": [],
        "taxonomic_record_url": "https://example.org/taxon/dicentra-formosa",
        "taxonomic_accessed_at": "2024-01-01",
        "taxonomy_conflict_resolution": "No conflict in this synthetic fixture.",
        "cultivar_or_group": "",
        "diagnostic_traits": {
            "growth_habit": "FIXTURE habit rhizomatous perennial",
            **{
                trait: f"FIXTURE documented {trait.replace('_', ' ')}."
                for trait in REQUIRED_TRAITS if trait != "growth_habit"
            },
            "leaf_arrangement": "FIXTURE basal leaves",
            "leaf_morphology": "FIXTURE finely divided",
            "diagnostic_features": "FIXTURE nodding flowers",
            "flower_structure": "FIXTURE heart-shaped",
            "fruit_or_seed_structure": "FIXTURE capsule",
            "root_or_storage_structure": "FIXTURE rhizome",
            "known_variation_or_uncertainty": "",
        },
        "reference_images": [
            {
                "path": f"refs/r{i}.png",
                "source_url": "https://example.org/x",
                "image_url": f"https://example.org/image{i}.png",
                "source_category": "botanical photograph",
                "creator": "Fixture Photographer",
                "license": "CC0",
                "license_url": "https://creativecommons.org/publicdomain/zero/1.0/",
                "view": view,
                "identified_taxon": "Dicentra formosa",
                "identification_authority": "Jo Botanist",
                "file_format": "PNG",
                "image_dimensions": [64, 64],
                "downloaded_at": "2024-01-01",
                "collection_or_observation_date": "unavailable",
                "geographic_location": "unavailable",
                "commercial_use": "permitted",
                "modifications_allowed": "permitted",
                "ai_input_permitted": True,
                "verified_reference": True,
                "rights_basis": "Synthetic test fixture.",
                "sha256": sha256_file(tmp_path / "refs" / f"r{i}.png"),
                "identity_review": {
                    "status": "approved", "reviewer": "Jo Botanist", "date": "2024-01-01",
                    "scope": "image_identity", "notes": "Synthetic approval.",
                },
                "rights_review": {
                    "status": "approved", "reviewer": "Rights Reviewer", "date": "2024-01-01",
                    "scope": "image_rights", "notes": "Synthetic approval.",
                },
            }
            for i, view in ((1, "whole plant"), (2, "flower close-up"))
        ],
        "sources": [
            {
                "source_id": source_id, "title": f"Source {index}",
                "url": f"https://publisher-{index}.example.org/profile",
                "publisher": f"Publisher {index}", "publisher_id": f"publisher-{index}",
                "source_category": "institutional", "source_type": "species profile",
                "supports": "morphology", "excerpt": "Synthetic supporting excerpt.",
                "locator": "Morphology section", "retrieval_method": "synthetic fixture",
                "availability_status": "available", "independence_key": f"publisher-{index}",
                "independence_assessment": "independent synthetic publishers",
                "review_status": "human-reviewed-approved",
                "review": {
                    "status": "approved", "reviewer": "Jo Botanist", "date": "2024-01-01",
                    "scope": "source_claims", "notes": "Synthetic approval.",
                },
                "claims": list(REQUIRED_TRAITS), "accessed_at": "2024-01-01",
                "published_at": "unavailable", "source_sha256": hashlib.sha256(
                    source_id.encode()
                ).hexdigest(), "http_status": 200,
            }
            for index, source_id in enumerate(("source-a", "source-b"), 1)
        ],
        "claim_support": {
            trait: ["source-a", "source-b"] for trait in REQUIRED_TRAITS
        },
        "candidate_sources": [],
        "human_verification": {
            "status": "approved", "scope": "taxonomy_and_morphology",
            "reviewer": "Jo Botanist", "date": "2024-01-01", "notes": "Synthetic approval.",
        },
    }
    evidence.update(changes)
    (tmp_path / "botanical_evidence" / "BLEEDING_HEART.json").write_text(json.dumps(evidence))
    return tmp_path


def _failed(report):
    return {c["name"] for c in report["checks"] if not c["ok"]}


def test_pilot_stops_for_the_real_repository_and_builds_no_prompts():
    from gardening.illustrations import pilot

    root = Path(__file__).resolve().parents[2]
    report = pilot.preflight(root, require_model=True, write=False)
    assert (
        not report["ok"]
        and any("evidence gate" in n for n in _failed(report))
        and any("manifest" in n for n in _failed(report))
    )
    with pytest.raises(ValueError, match="pilot stopped"):
        pilot.locked_prompts(root, write=False)


def test_pilot_passes_complete_evidence_and_locks_prompts_to_every_trait(tmp_path):
    from gardening.illustrations import pilot

    repo = _pilot_repo(tmp_path)
    assert pilot.preflight(repo, require_model=False)["ok"]
    record = pilot.locked_prompts(repo)
    assert (
        set(record["styles"]) == set(pilot.PILOT_STYLES)
        and len({v["prompt_sha256"] for v in record["styles"].values()}) == 2
    )
    assert all("FIXTURE rhizome" in v["prompt"] for v in record["styles"].values())
    assert (repo / pilot.PILOT_DIR / "BLEEDING_HEART" / "PROMPT_PROVENANCE.json").is_file()


@pytest.mark.parametrize(
    "changes,expected",
    [
        (
            {"human_verification": {"reviewer": "Copilot bot", "date": "2026-02-01", "notes": "x"}},
            "named person",
        ),
        ({"accepted_name": "Lamprocapnos spectabilis"}, "identity"),
        (
            {
                "reference_images": [
                    {
                        "path": "plant_illustrations/historical_style_references/_unverified/a.png",
                        "source_url": "https://e.org/a",
                        "creator": "x",
                        "license": "PD",
                        "view": "whole plant",
                        "ai_input_permitted": True,
                    },
                    {
                        "path": "refs/r2.png",
                        "source_url": "https://e.org/b",
                        "creator": "x",
                        "license": "CC0",
                        "view": "flower close-up",
                        "ai_input_permitted": True,
                    },
                ]
            },
            "historical",
        ),
    ],
)
def test_pilot_stop_conditions(tmp_path, changes, expected):
    from gardening.illustrations import pilot

    report = pilot.preflight(_pilot_repo(tmp_path, **changes), require_model=False, write=False)
    assert not report["ok"] and any(expected in n for n in _failed(report))


def test_pilot_rejects_placeholder_traits_and_accepts_written_reconciliation(tmp_path):
    from gardening.illustrations import pilot

    repo = _pilot_repo(tmp_path)
    path = repo / "botanical_evidence/BLEEDING_HEART.json"
    data = json.loads(path.read_text())
    data["diagnostic_traits"]["leaf_morphology"] = "Leaves require species-level verification"
    path.write_text(json.dumps(data))
    assert any(
        "placeholder" in n for n in _failed(pilot.preflight(repo, require_model=False, write=False))
    )
    data["diagnostic_traits"]["leaf_morphology"] = "finely divided"
    data["accepted_name"] = "Dicentra formosa subsp. formosa"
    path.write_text(json.dumps(data))
    assert any(
        "identity" in n for n in _failed(pilot.preflight(repo, require_model=False, write=False))
    )
    data["name_reconciliation"] = (
        "Subspecies recognised by the cited flora; registry will be updated."
    )
    path.write_text(json.dumps(data))
    assert pilot.preflight(repo, require_model=False, write=False)["ok"]


def test_pilot_blank_template_references_do_not_satisfy_view_check():
    from gardening.illustrations import pilot

    root = Path(__file__).resolve().parents[2]
    assert any(
        "references present" in n
        for n in _failed(pilot.preflight(root, require_model=False, write=False))
    )


def test_taxonomy_draft_flags_synonyms_and_never_verifies(tmp_path):
    from gardening.illustrations import pilot

    repo = _pilot_repo(tmp_path)
    before = (repo / "botanical_evidence/BLEEDING_HEART.json").read_text()
    reply = {
        "usageKey": 9,
        "scientificName": "Lamprocapnos formosa",
        "canonicalName": "Lamprocapnos formosa",
        "rank": "SPECIES",
        "status": "SYNONYM",
        "matchType": "EXACT",
        "family": "Papaveraceae",
    }
    draft = pilot.draft_taxonomy(repo, pilot.PILOT_PLANT_ID, lambda url: json.dumps(reply).encode())
    assert (
        draft["verified"] is False
        and draft["reconciliation_needed"]
        and len(draft["reconciliation_reasons"]) == 2
    )
    assert (repo / "botanical_evidence/BLEEDING_HEART.json").read_text() == before
    report = pilot.preflight(repo, require_model=False, write=False)
    assert report["ok"] is False and any("identity" in n for n in _failed(report))
    with pytest.raises(ValueError):
        pilot.gbif_fetch("https://evil.example.com/v1/species/match")


def test_review_package_leaves_verdicts_blank_and_flags_stale_evidence(tmp_path):
    from gardening.illustrations import pilot

    repo = _pilot_repo(tmp_path)
    with pytest.raises(ValueError, match="no pilot candidates"):
        pilot.review_package(repo)
    directory = repo / pilot.PENDING / "BLEEDING_HEART"
    directory.mkdir(parents=True)
    (directory / "c1.png").write_bytes(_png_bytes())
    sidecar = {
        "art_direction": {"style_id": "victorian-engraving"},
        "image_sha256": sha256_file(directory / "c1.png"),
        "evidence_sha256": "0" * 64,
        "model": "m",
        "backend": "comfyui",
        "seed": 1,
        "prompt_sha256": "p",
        "status": "pending-human-review",
    }
    (directory / "c1.json").write_text(json.dumps(sidecar))
    text = pilot.review_package(repo).read_text()
    assert "Nothing here is approved" in text and "stale" in text and "FIXTURE rhizome" in text
    package = json.loads(
        (repo / pilot.PILOT_DIR / "BLEEDING_HEART/REVIEW_PACKAGE.json").read_text()
    )
    assert package["approval"].startswith("none") and all(
        c["verdict"] == "" for c in package["candidates"][0]["checklist"]
    )


def test_artifact_guard_allows_pilot_records_but_not_images(tmp_path):
    from gardening.illustrations import artifact_guard

    (tmp_path / "pilot/x").mkdir(parents=True)
    (tmp_path / "pilot/x/PREFLIGHT.json").write_text("{}")
    assert artifact_guard.verify_artifact(tmp_path) == []
    (tmp_path / "pilot/x/a.png").write_bytes(_png_bytes())
    assert any("JSON or Markdown" in p for p in artifact_guard.verify_artifact(tmp_path))


def test_pilot_generation_workflow_runs_preflight_before_generating():
    root = Path(__file__).resolve().parents[2]
    text = (root / ".github/workflows/pilot-generate-bleeding-heart.yml").read_text()
    assert text.index("pilot preflight") < text.index("pilot run") and "dry_run" not in text
    assert "verify-artifact" in text and "persist-credentials: false" in text


def test_ai_input_status_has_three_states_and_creative_commons_stays_pending():
    from gardening.illustrations import acquisition

    assert acquisition.classify_licence("CC BY 4.0")["ai_input"] == "unverified"
    assert acquisition.classify_licence("CC BY-SA 3.0")["ai_input"] == "unverified"
    assert acquisition.ai_input_status("unverified") == "AI_INPUT_PENDING_REVIEW"
    assert acquisition.ai_input_status("permitted") == "AI_INPUT_PERMITTED"
    assert acquisition.ai_input_status("not-permitted") == "AI_INPUT_PROHIBITED"


def test_catalogue_marks_queued_commons_photographs_pending_not_permitted():
    from gardening.illustrations import reference_catalogue as cat

    root = Path(__file__).resolve().parents[2]
    queued = [e for e in cat.collect(root) if e["category"] == "botanical-evidence"]
    assert queued and {e["ai_input_status"] for e in queued} == {"AI_INPUT_PENDING_REVIEW"}


def test_model_flags_need_a_named_dated_human_reviewer():
    from gardening.illustrations import model_manifest

    root = Path(__file__).resolve().parents[2]
    entry = dict(
        json.loads((root / "comfyui/model_manifest.json").read_text())["models"][
            "sd_xl_base_1.0.safetensors"
        ]
    )
    entry.update(weights_licence_verified=True, ai_illustration_use_permitted=True)
    assert any("licence_reviewed_by" in p for p in model_manifest.model_problems("m", entry))
    entry.update(licence_reviewed_by="GitHub Copilot", licence_reviewed_on="2026-02-01")
    assert any("licence_reviewed_by" in p for p in model_manifest.model_problems("m", entry))
    entry.update(licence_reviewed_by="Jo Owner")
    assert model_manifest.model_problems("m", entry) == []


def test_plan_reconciliation_accounts_for_all_137_records_without_changing_them():
    from gardening.validation import plan_reconciliation as pr

    root = Path(__file__).resolve().parents[2]
    before = (root / "plant_registry.csv").read_bytes()
    result = pr.reconcile(root, write=False)
    assert (
        result["plan_entries"] == result["stated_total"] == 125
        and not result["section_count_mismatches"]
    )
    assert result["plan_without_registry_match"] == []
    assert (
        result["unique_registry_records_matched"] + len(result["registry_without_plan_entry"])
        == result["registry_records"]
        == 137
    )
    assert {r["plan_name"] for r in result["repeated_in_plan"]} == {"Asparagus", "Garry Oak"}
    assert ["plant-hyacinth", "plant-hyacinths"] in [
        sorted(x) for x in result["registry_duplicate_name_candidates"]
    ]
    assert (root / "plant_registry.csv").read_bytes() == before


def test_plan_normalisation_handles_plurals_without_merging_distinct_plants():
    from gardening.validation.plan_reconciliation import normalise

    assert normalise("Strawberries") == normalise("Strawberry") and normalise(
        "Tomatoes"
    ) == normalise("Tomato")
    assert normalise("Camas") != normalise("Camassia") and normalise("Snapdragons") != normalise(
        "Antirrhinum"
    )


def test_historical_review_manifest_is_complete_and_unapproved():
    import csv as _csv

    from gardening.illustrations import historical_review as hr

    root = Path(__file__).resolve().parents[2]
    rows = list(
        _csv.DictReader(
            (root / hr.OUT_DIR / "REVIEW_MANIFEST.csv").open(newline="", encoding="utf-8")
        )
    )
    assert len(rows) == 70 and len({r["sha256"] for r in rows}) == 68
    assert len({r["exact_duplicate_group"] for r in rows if r["exact_duplicate_group"]}) == 2
    assert len(hr._pairs(rows)) == 7
    assert hr.validate_manifest(rows) == []
    assert all(
        r["publication_suitability"] == "UNRESOLVED" and r["licence"] == "UNKNOWN" for r in rows
    )
    assert len(list((root / hr.OUT_DIR / "records").glob("IMG-HIST-*.json"))) == 70
    assert (root / hr.OUT_DIR / "CONTACT_SHEET.pdf").read_bytes().startswith(b"%PDF")


def test_historical_review_decisions_need_named_human_and_full_provenance():
    from gardening.illustrations import historical_review as hr

    base = {
        "image_id": "X",
        "creator": "A. Artist",
        "source": "S",
        "licence": "CC0",
        "identity_decision": "ACCEPTED",
        "provenance_decision": "ACCEPTED",
        "licence_decision": "ACCEPTED",
        "publication_suitability": "APPROVED",
        "reviewer": "Jane Botanist",
        "review_date": "2026-11-29",
    }
    assert hr.validate_manifest([base]) == []
    assert hr.validate_manifest([{**base, "reviewer": "github-actions[bot]"}])
    assert hr.validate_manifest([{**base, "review_date": ""}])
    assert hr.validate_manifest([{**base, "licence": "UNKNOWN"}])
    assert hr.validate_manifest([{**base, "licence_decision": "UNRESOLVED"}])


def _gpu_manifest(tmp_path, cleared=True):
    entry = {
        "kind": "checkpoint",
        "version": "v",
        "sha256": hashlib.sha256(b"weights").hexdigest(),
        "weights_licence": "L",
        "weights_licence_url": "https://e.org/l",
        "source_url": "https://e.org/w.safetensors",
        "size_bytes": 7,
        "weights_licence_verified": cleared,
        "ai_illustration_use_permitted": cleared,
    }
    if cleared:
        entry.update(licence_reviewed_by="Jo Owner", licence_reviewed_on="2026-02-02")
    path = tmp_path / "manifest.json"
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "models": {"sd_xl_base_1.0.safetensors": entry},
                "workflows": {},
                "allowed_node_classes": [],
            }
        )
    )
    return path


def _fake_factory(checkpoint):
    def generate(prompt, negative, init, strength, steps, guidance, seed, width, height):
        return Image.new("RGB", (width, height), (seed % 255, 120, 90))

    return generate, {"torch": "fixture"}


def _gpu_run(tmp_path, repo, request, **kwargs):
    from gardening.illustrations import gpu_jobs, gpu_runner

    (tmp_path / "w.bin").write_bytes(b"weights")
    out = repo / gpu_jobs.RESULTS_DIR / request["job_id"]
    request_file = repo / gpu_jobs.JOBS_DIR / request["job_id"] / "request.json"
    code = gpu_runner.run(
        request_file,
        out,
        repo,
        tmp_path / "w.bin",
        backend="kaggle",
        log=lambda m: None,
        gpu_probe=kwargs.pop("gpu_probe", lambda: {"name": "Tesla T4", "vram_mb": 15360}),
        pipeline_factory=_fake_factory,
        **kwargs,
    )
    return code, out


def test_gpu_prepare_refuses_without_evidence_or_cleared_model(tmp_path):
    from gardening.illustrations import gpu_jobs

    repo = _pilot_repo(tmp_path)
    with pytest.raises(gpu_jobs.JobError, match="licence"):
        gpu_jobs.prepare(
            repo,
            "plant-bleeding-heart",
            manifest=_gpu_manifest(tmp_path, cleared=False),
            write=False,
        )
    (tmp_path / "other").mkdir()
    unverified = _pilot_repo(tmp_path / "other", taxon_verified=False)
    with pytest.raises(gpu_jobs.JobError, match="taxon"):
        gpu_jobs.prepare(
            unverified, "plant-bleeding-heart", manifest=_gpu_manifest(tmp_path), write=False
        )


def test_gpu_job_round_trip_ingests_only_pending_candidates(tmp_path):
    from gardening.illustrations import gpu_jobs

    repo = _pilot_repo(tmp_path)
    manifest = _gpu_manifest(tmp_path)
    request = gpu_jobs.prepare(
        repo, "plant-bleeding-heart", count=2, size="256x384", manifest=manifest
    )
    assert [i["seed"] for i in request["images"]] == [
        i["seed"]
        for i in gpu_jobs.prepare(
            repo, "plant-bleeding-heart", count=2, size="256x384", manifest=manifest, write=False
        )["images"]
    ]
    code, out = _gpu_run(tmp_path, repo, request)
    assert code == 0 and json.loads((out / "result.json").read_text())["status"] == "completed"
    assert gpu_jobs.validate_result(repo, out, manifest=manifest)[2] == []
    stored = gpu_jobs.ingest(repo, out, manifest=manifest)
    assert len(stored) == 2 and all("pending_review" in str(p) for p in stored)
    sidecar = json.loads(stored[0].with_suffix(".json").read_text())
    assert sidecar["status"] == "pending-human-review" and sidecar["backend"] == "gpu-kaggle"
    assert not (repo / "plant_illustrations/approved").exists()
    assert gpu_jobs.ingest(repo, out, manifest=manifest) == []


def test_gpu_ingest_rejects_tampering_and_changed_evidence(tmp_path):
    from gardening.illustrations import gpu_jobs

    repo = _pilot_repo(tmp_path)
    manifest = _gpu_manifest(tmp_path)
    request = gpu_jobs.prepare(repo, "plant-bleeding-heart", size="256x384", manifest=manifest)
    _, out = _gpu_run(tmp_path, repo, request)
    image = next(out.glob("*.png"))
    original = image.read_bytes()
    Image.new("RGB", (256, 384), (1, 2, 3)).save(image)
    assert any(
        "hash mismatch" in p for p in gpu_jobs.validate_result(repo, out, manifest=manifest)[2]
    )
    image.write_bytes(original)
    (out / "extra.sh").write_text("x")
    assert any(
        "not an allowed" in p for p in gpu_jobs.validate_result(repo, out, manifest=manifest)[2]
    )
    (out / "extra.sh").unlink()
    path = repo / "botanical_evidence/BLEEDING_HEART.json"
    data = json.loads(path.read_text())
    data["diagnostic_traits"]["growth_habit"] = "FIXTURE changed"
    path.write_text(json.dumps(data))
    assert any(
        "changed since" in p for p in gpu_jobs.validate_result(repo, out, manifest=manifest)[2]
    )
    with pytest.raises(gpu_jobs.JobError):
        gpu_jobs.ingest(repo, out, manifest=manifest)
    assert not (repo / "plant_illustrations/pending_review").exists()


def test_gpu_runner_stops_cleanly_without_gpu_and_never_loads_wrong_checkpoint(tmp_path):
    from gardening.illustrations import gpu_jobs, gpu_runner

    repo = _pilot_repo(tmp_path)
    request = gpu_jobs.prepare(
        repo, "plant-bleeding-heart", size="256x384", manifest=_gpu_manifest(tmp_path)
    )

    def no_gpu():
        raise gpu_runner.GpuUnavailable("none")

    code, out = _gpu_run(tmp_path, repo, request, gpu_probe=no_gpu)
    assert code == gpu_runner.EXIT_NO_GPU and not out.exists()
    code, _ = _gpu_run(
        tmp_path, repo, request, gpu_probe=lambda: {"name": "small", "vram_mb": 4096}
    )
    assert code == gpu_runner.EXIT_NO_GPU
    (tmp_path / "w.bin").write_bytes(b"other")
    request_file = repo / gpu_jobs.JOBS_DIR / request["job_id"] / "request.json"
    code = gpu_runner.run(
        request_file,
        out,
        repo,
        tmp_path / "w.bin",
        gpu_probe=lambda: {"name": "T4", "vram_mb": 15360},
        pipeline_factory=lambda c: (_ for _ in ()).throw(AssertionError("must not load")),
        log=lambda m: None,
    )
    assert code == gpu_runner.EXIT_REFUSED


def test_gpu_runner_resumes_after_time_budget(tmp_path):
    from gardening.illustrations import gpu_jobs, gpu_runner

    repo = _pilot_repo(tmp_path)
    request = gpu_jobs.prepare(
        repo, "plant-bleeding-heart", count=3, size="256x384", manifest=_gpu_manifest(tmp_path)
    )
    ticks = iter([0, 0, 0, 1, 1, 2, 9999, 9999, 9999])
    code, out = _gpu_run(tmp_path, repo, request, max_minutes=1, clock=lambda: next(ticks) * 60)
    assert (
        code == gpu_runner.EXIT_BUDGET
        and len(json.loads((out / "result.json").read_text())["images"]) == 1
    )
    code, _ = _gpu_run(tmp_path, repo, request)
    assert code == 0 and len(json.loads((out / "result.json").read_text())["images"]) == 3


def test_gpu_backend_detection_and_notebooks_share_one_interface():
    from gardening.illustrations import gpu_notebooks, gpu_runner

    assert gpu_runner.detect_backend({"KAGGLE_KERNEL_RUN_TYPE": "x"}, {}) == "kaggle"
    assert gpu_runner.detect_backend({}, {"google.colab": object()}) == "colab"
    assert gpu_runner.detect_backend({}, {}) == "local"
    root = Path(__file__).resolve().parents[2]
    sources = {}
    for backend, rel in gpu_notebooks.NOTEBOOKS.items():
        committed = json.loads((root / rel).read_text())
        assert committed == gpu_notebooks.render(backend)
        sources[backend] = "".join("".join(c["source"]) for c in committed["cells"])
    for text in sources.values():
        assert "gardening.illustrations.gpu_runner" in text and 'gpu", "prepare' in text
        assert "pip install" not in text.lower() or "nvidia-smi" in text
        assert "token" not in text.lower() and "api_key" not in text.lower()


def test_cpu_ci_is_cpu_only_and_secret_free():
    text = (WORKFLOWS / "cpu-ci.yml").read_text()
    wf = load("cpu-ci.yml")
    assert "pull_request" in wf["on"] and wf["on"]["push"]["branches"] == ["main"]
    assert wf["permissions"] == {"contents": "read"}
    for job in wf["jobs"].values():
        assert job["runs-on"] == "ubuntu-latest"
    lowered = text.lower()
    for forbidden in (
        "secrets.",
        "gpu",
        "huggingface",
        "illustrations batch",
        "illustrations pilot",
        "curl ",
        "wget ",
        "api_key",
        "self-hosted",
    ):
        assert forbidden not in lowered.replace("no gpu", "").replace("gpu generation", ""), (
            forbidden
        )


def test_auto_rebuild_is_cpu_only_verified_before_push_and_never_touches_secrets():
    wf = load("auto-rebuild-deliverables.yml")
    text = (WORKFLOWS / "auto-rebuild-deliverables.yml").read_text()
    assert wf["permissions"] == {"contents": "read"}
    assert set(wf["on"]) == {"push", "workflow_dispatch"} and wf["on"]["push"]["branches"] == [
        "main"
    ]
    assert (
        "secrets." not in text and "illustrations batch" not in text and "self-hosted" not in text
    )
    assert (
        text.index("gardening build all") < text.index("verify-artifact") < text.index("git push")
    )
    assert "gardening validate" in text[: text.index("gardening build all")]
    assert "SOURCE_SHA256SUMS.txt" in text
