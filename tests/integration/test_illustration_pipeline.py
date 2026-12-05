import base64
import csv
import hashlib
import io
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from PIL import Image

import generate_illustrations as generator
from build_encyclopedia_outputs import build_illustration_asset_manifest
from build_final_encyclopedia_pdf import SOURCE_FILES, build_pdf, load_plant_illustrations
from illustration_assets import ORGANS, sha256_file, sha256_json


def image(path: Path, color: str = "red") -> None:
    Image.new("RGB", (20, 30), color).save(path)


@pytest.fixture
def ready(tmp_path: Path):
    registry = tmp_path / "plant_registry_enriched.csv"
    registry.write_text(
        "plant_id,category,display_name,latin_name\nplant-iris,flower,Iris,Iris germanica\n",
        encoding="utf-8",
    )
    illustration_dir = tmp_path / "plant_illustrations"
    illustration_dir.mkdir()
    (illustration_dir / "illustration_manifest.csv").write_text(
        "plant_id,filename,approval_status\nplant-iris,IRIS.png,pending\n",
        encoding="utf-8",
    )
    row = generator.read_registry(registry)[0]
    evidence = generator.evidence_template(row)
    evidence.update(
        accepted_name="Iris germanica", taxon_verified=True, taxonomic_authority="Flora",
        taxonomic_rank="SPECIES", taxonomic_status="ACCEPTED", taxonomic_authorship="L.",
        taxonomic_family="Iridaceae", taxonomic_genus="Iris", taxonomic_species="germanica",
        taxonomic_synonyms=[], taxonomic_record_url="https://example.org/taxon/iris-germanica",
        taxonomic_accessed_at="2024-01-01",
        taxonomy_conflict_resolution="No conflict in this synthetic fixture.",
    )
    evidence["human_verification"] = {
        "status": "approved",
        "scope": "taxonomy_and_morphology",
        "reviewer": "Botanist Reviewer",
        "date": "2024-01-01",
        "notes": "Checked",
    }
    for field in generator.TRAITS:
        evidence["diagnostic_traits"][field] = "Verified trait"
    for i, ref in enumerate(evidence["reference_images"]):
        image(tmp_path / f"ref{i}.png", ("red", "green")[i])
        ref.update(
            path=f"ref{i}.png",
            creator="Photographer",
            license="CC0",
            source_url=f"https://example.org/ref{i}",
            source_category="botanical photograph",
            image_url=f"https://example.org/image{i}.png",
            license_url="https://creativecommons.org/publicdomain/zero/1.0/",
            identified_taxon="Iris germanica",
            identification_authority="Botanist",
            verified_reference=True,
            commercial_use="permitted",
            modifications_allowed="permitted",
            ai_input_permitted=True,
            rights_basis="Synthetic test fixture.",
            file_format="PNG",
            image_dimensions=[20, 30],
            downloaded_at="2024-01-01",
            collection_or_observation_date="unavailable",
            geographic_location="unavailable",
            sha256=sha256_file(tmp_path / f"ref{i}.png"),
            identity_review={
                "status": "approved", "reviewer": "Botanist Reviewer", "date": "2024-01-01",
                "scope": "image_identity", "notes": "Checked",
            },
            rights_review={
                "status": "approved", "reviewer": "Rights Reviewer", "date": "2024-01-01",
                "scope": "image_rights", "notes": "Checked",
            },
        )
    for i, source in enumerate(evidence["sources"]):
        source_id = f"source-{i}"
        publisher_id = f"publisher-{i}"
        source.update(
            source_id=source_id, title=f"Source {i}", url=f"https://example.org/source{i}",
            supports="Morphology", publisher=f"Publisher {i}", publisher_id=publisher_id,
            source_category="institutional", source_type="species profile",
            excerpt="Synthetic supporting excerpt.", locator="Morphology section",
            retrieval_method="synthetic test fixture", availability_status="available",
            independence_key=publisher_id, independence_assessment="independent fixture source",
            review_status="human-reviewed-approved",
            review={
                "status": "approved", "reviewer": "Botanist Reviewer", "date": "2024-01-01",
                "scope": "source_claims", "notes": "Checked",
            },
            claims=list(generator.TRAITS), accessed_at="2024-01-01", published_at="unavailable",
            source_sha256=hashlib.sha256(source_id.encode()).hexdigest(), http_status=200,
        )
    evidence["claim_support"] = {
        trait: ["source-0", "source-1"] for trait in generator.TRAITS
    }
    path = tmp_path / "botanical_evidence" / "IRIS.json"
    generator.write_json(path, evidence)
    return tmp_path, row, evidence


def test_evidence_rejects_duplicate_photographs_and_wrong_taxon(ready):
    repo, row, evidence = ready
    path = repo / "botanical_evidence" / "IRIS.json"
    evidence["reference_images"][1]["path"] = "ref0.png"
    generator.write_json(path, evidence)
    with pytest.raises(ValueError, match="distinct images"):
        generator.read_evidence(path, row, repo)
    evidence["plant_key"] = "ROSE"
    generator.write_json(path, evidence)
    with pytest.raises(ValueError, match="match the registry"):
        generator.read_evidence(path, row, repo)


def test_import_approve_and_publication_gate(ready, capsys):
    repo, _, _ = ready
    legacy = repo / "legacy.png"
    image(legacy)
    prefix = ["--repo", str(repo)]
    import_args = prefix + [
        "import",
        "--plant",
        "Iris",
        "--candidate",
        "legacy",
        "--image",
        str(legacy),
        "--provenance",
        "Owned illustration",
    ]
    assert run_cli(import_args) == 0
    assert not load_plant_illustrations(repo)
    checklist = repo / "review.json"
    checklist.write_text(
        json.dumps(
            {
                **{k: "pass" for k in ORGANS},
                "style": "pass",
                "identity": "pass",
                "overall_suitability": "pass",
                "art_direction_standard": "pass",
            }
        )
    )
    approval = prefix + [
        "approve",
        "--plant",
        "Iris",
        "--candidate",
        "legacy",
        "--checklist",
        str(checklist),
        "--reviewer",
        "Reviewer",
        "--notes",
        "Compared every visible part against sources.",
        "--rights-reviewer",
        "Rights reviewer",
        "--rights-basis",
        "Fixture rights",
    ]
    assert run_cli(approval) == 0
    approve_manifest(repo)
    assets = load_plant_illustrations(repo)
    assert assets["plant-iris"].name == "IRIS.png"
    manifest = repo / "plant_illustrations" / "illustration_manifest.csv"
    manifest.write_text(
        "plant_id,filename,approval_status\nplant-rose,IRIS.png,approved\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="does not match plant ID"):
        load_plant_illustrations(repo)
    approve_manifest(repo)
    sidecar = assets["plant-iris"].with_suffix(".json")
    original = sidecar.read_text(encoding="utf-8")
    mismatched = json.loads(original)
    mismatched["evidence"]["plant_key"] = "ROSE"
    mismatched["evidence_sha256"] = sha256_json(mismatched["evidence"])
    sidecar.write_text(json.dumps(mismatched), encoding="utf-8")
    with pytest.raises(ValueError, match="matching evidence"):
        load_plant_illustrations(repo)
    sidecar.write_text(original, encoding="utf-8")
    build_illustration_asset_manifest(repo)
    with (repo / "plant_illustrations" / "illustration_asset_manifest.csv").open(
        newline=""
    ) as handle:
        assert next(csv.DictReader(handle))["asset_status"] == "pending-review"
    image(assets["plant-iris"], "blue")
    with pytest.raises(ValueError, match="matching evidence"):
        load_plant_illustrations(repo)
    assert "changed after review" in capsys.readouterr().err


def run_cli(args: list[str]) -> int:
    from unittest.mock import patch

    with patch("sys.argv", ["generate_illustrations.py", *args]):
        return generator.main()


def approve_manifest(repo: Path) -> None:
    (repo / "plant_illustrations" / "illustration_manifest.csv").write_text(
        "plant_id,filename,approval_status\nplant-iris,IRIS.png,approved\n",
        encoding="utf-8",
    )


def test_approval_rejects_changed_evidence_and_unreviewed_style(ready):
    repo, _, evidence = ready
    source = repo / "legacy.png"
    image(source)
    prefix = ["--repo", str(repo)]
    assert (
        run_cli(
            prefix
            + [
                "import",
                "--plant",
                "Iris",
                "--candidate",
                "test",
                "--image",
                str(source),
                "--provenance",
                "Owned",
            ]
        )
        == 0
    )
    checklist = repo / "review.json"
    checklist.write_text(json.dumps({**{k: "pass" for k in ORGANS}, "style": "fail"}))
    args = prefix + [
        "approve",
        "--plant",
        "Iris",
        "--candidate",
        "test",
        "--checklist",
        str(checklist),
        "--reviewer",
        "Reviewer",
        "--notes",
        "Compared with references",
        "--rights-reviewer",
        "Rights reviewer",
        "--rights-basis",
        "Fixture rights",
    ]
    assert run_cli(args) == 1
    checklist.write_text(
        json.dumps(
            {
                **{k: "pass" for k in ORGANS},
                "style": "pass",
                "identity": "pass",
                "overall_suitability": "pass",
                "art_direction_standard": "pass",
            }
        )
    )
    evidence["accepted_name"] = "Iris pallida"
    generator.write_json(repo / "botanical_evidence" / "IRIS.json", evidence)
    assert run_cli(args) == 1
    assert not load_plant_illustrations(repo)


def test_generation_records_pending_and_blocks_changed_reference(ready, monkeypatch):
    repo, _, _ = ready

    def fake_backend(args, prompt, output, refs):
        assert len(refs) == 2
        image(output)
        return "photographs"

    monkeypatch.setattr(generator, "run_backend", fake_backend)
    prefix = ["--repo", str(repo)]
    assert run_cli(prefix + ["generate", "--plant", "Iris", "--candidate", "one"]) == 0
    assert not load_plant_illustrations(repo)
    checklist = repo / "review.json"
    checklist.write_text(
        json.dumps(
            {
                **{k: "pass" for k in ORGANS},
                "style": "pass",
                "identity": "pass",
                "overall_suitability": "pass",
                "art_direction_standard": "pass",
            }
        )
    )
    image(repo / "ref0.png", "blue")
    assert (
        run_cli(
            prefix
            + [
                "approve",
                "--plant",
                "Iris",
                "--candidate",
                "one",
                "--checklist",
                str(checklist),
                "--reviewer",
                "Reviewer",
                "--notes",
                "Checked",
                "--rights-reviewer",
                "Rights reviewer",
                "--rights-basis",
                "Fixture rights",
            ]
        )
        == 1
    )


def test_openai_uses_photographs_and_portrait_size(ready, monkeypatch):
    repo, _, _ = ready
    buf = io.BytesIO()
    Image.new("RGB", (20, 30), "red").save(buf, format="PNG")

    def edit(**kwargs):
        assert kwargs["size"] == "1024x1536"
        assert len(kwargs["image"]) == 2
        assert all(handle.read(8) == b"\x89PNG\r\n\x1a\n" for handle in kwargs["image"])
        return SimpleNamespace(
            data=[SimpleNamespace(b64_json=base64.b64encode(buf.getvalue()).decode())]
        )

    monkeypatch.setitem(
        sys.modules,
        "openai",
        SimpleNamespace(OpenAI=lambda: SimpleNamespace(images=SimpleNamespace(edit=edit))),
    )
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    assert run_cli(["--repo", str(repo), "generate", "--plant", "Iris"]) == 0
    metadata = json.loads(
        (repo / "plant_illustrations/pending_review/IRIS/openai-32.json").read_text()
    )
    assert metadata["conditioning"] == "photographs"


def test_gemini_uses_references_and_records_pending_candidate(ready, monkeypatch):
    repo, _, _ = ready
    style_reference = repo / "ref0.png"
    generator.write_json(
        style_reference.with_suffix(style_reference.suffix + ".style.json"),
        {
            "schema_version": 1,
            "file": style_reference.name,
            "image_sha256": generator.sha256_file(style_reference),
            "creator": "Fixture owner",
            "license": "Owner permission",
            "permission_basis": "Written permission for style conditioning",
            "rights_verified_by": "Fixture reviewer",
            "rights_verified_at": "2026-01-01",
            "ai_input_permitted": True,
            "visual_scope": "style-only",
        },
    )
    buf = io.BytesIO()
    Image.new("RGB", (20, 30), "red").save(buf, format="JPEG")

    def generate_content(**kwargs):
        assert kwargs["model"] == "custom-gemini-image"
        assert len(kwargs["contents"]) == 4
        assert all(isinstance(item, Image.Image) for item in kwargs["contents"][1:])
        assert kwargs["config"].response_modalities == ["IMAGE"]
        assert kwargs["config"].image_config.aspect_ratio == "2:3"
        return SimpleNamespace(
            parts=[
                SimpleNamespace(
                    inline_data=SimpleNamespace(mime_type="image/jpeg", data=buf.getvalue())
                )
            ]
        )

    install_fake_gemini(monkeypatch, generate_content)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert (
        run_cli(
            [
                "--repo",
                str(repo),
                "generate",
                "--plant",
                "Iris",
                "--backend",
                "gemini",
                "--model",
                "custom-gemini-image",
                "--style-reference",
                str(style_reference),
            ]
        )
        == 0
    )
    pending = repo / "plant_illustrations/pending_review/IRIS"
    metadata = json.loads((pending / "gemini-32.json").read_text())
    assert metadata["status"] == "pending-human-review"
    assert metadata["backend"] == "gemini"
    assert metadata["model"] == "custom-gemini-image"
    assert metadata["conditioning"] == "photographs"
    assert metadata["seed"] is None
    assert "test-key" not in json.dumps(metadata)
    with Image.open(pending / "gemini-32.png") as candidate:
        assert candidate.format == "PNG"
        assert candidate.height > candidate.width
    assert not load_plant_illustrations(repo)


def install_fake_gemini(monkeypatch, generate_content):
    import types as python_types

    class APIError(Exception):
        code = 400

    sdk = python_types.ModuleType("google.genai")
    sdk.Client = lambda **kwargs: SimpleNamespace(
        models=SimpleNamespace(generate_content=generate_content)
    )
    sdk.errors = SimpleNamespace(APIError=APIError)
    sdk.types = SimpleNamespace(
        GenerateContentConfig=lambda **kwargs: SimpleNamespace(**kwargs),
        ImageConfig=lambda **kwargs: SimpleNamespace(**kwargs),
    )
    google = python_types.ModuleType("google")
    google.genai = sdk
    monkeypatch.setitem(sys.modules, "google", google)
    monkeypatch.setitem(sys.modules, "google.genai", sdk)
    return APIError


def test_gemini_reports_missing_key_and_empty_or_failed_response(ready, monkeypatch, capsys):
    repo, _, _ = ready
    args = ["--repo", str(repo), "generate", "--plant", "Iris", "--backend", "gemini"]
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    assert run_cli(args) == 1
    assert "GEMINI_API_KEY is not set" in capsys.readouterr().err

    should_fail = False

    def respond(**kwargs):
        if should_fail:
            raise error_type("provider rejected request")
        return SimpleNamespace(parts=[])

    error_type = install_fake_gemini(monkeypatch, respond)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key")
    assert run_cli(args) == 1
    assert "returned no image" in capsys.readouterr().err
    assert not (repo / "plant_illustrations/pending_review/IRIS/gemini-32.png").exists()

    should_fail = True
    assert run_cli(args) == 1
    assert "Gemini image request failed (HTTP 400)" in capsys.readouterr().err


@pytest.mark.parametrize("backend", ["o1", "i1", "kandinsky"])
def test_local_backends_construct_upstream_commands(ready, monkeypatch, backend):
    repo, _, _ = ready

    def fake_run(command, **kwargs):
        if backend == "o1":
            assert "--ref_images" in command
            assert command[command.index("--width") + 1] == "1024"
            out = command[command.index("--output_image") + 1]
        elif backend == "i1":
            assert "illustration_i1.py" in command[1]
            out = command[command.index("--output") + 1]
        else:
            assert "k5_lite_t2i_sft_hd.yaml" in command[command.index("--config") + 1]
            out = command[command.index("--output_filename") + 1]
        image(Path(out))

    monkeypatch.setattr(generator.subprocess, "run", fake_run)
    args = ["--repo", str(repo), "generate", "--plant", "Iris", "--backend", backend]
    if backend != "i1":
        args += ["--backend-dir", str(repo)]
    if backend == "o1":
        args += ["--model", str(repo / "checkpoint")]
    assert run_cli(args) == 0
    metadata = json.loads(
        (repo / f"plant_illustrations/pending_review/IRIS/{backend}-32.json").read_text()
    )
    assert metadata["conditioning"] == ("photographs" if backend == "o1" else "text-only")


def test_text_only_backend_rejects_visual_conditioning(ready):
    repo, _, _ = ready
    assert (
        run_cli(
            [
                "--repo",
                str(repo),
                "generate",
                "--plant",
                "Iris",
                "--backend",
                "i1",
                "--style-reference",
                str(repo / "ref0.png"),
            ]
        )
        == 1
    )


def test_plantgen_render_is_retained_and_sent_as_geometry(ready, monkeypatch):
    repo, _, evidence = ready
    evidence["plantgen_species"] = "iris-germanica"
    generator.write_json(repo / "botanical_evidence/IRIS.json", evidence)

    def fake_run(command, **kwargs):
        assert command[1:3] == ["render", "iris-germanica"]
        image(Path(command[command.index("--out") + 1]), "green")

    def fake_backend(args, prompt, output, refs):
        assert len(refs) == 3
        assert "tentative geometry aid" in prompt
        image(output)
        return "photographs"

    monkeypatch.setattr(generator.subprocess, "run", fake_run)
    monkeypatch.setattr(generator, "run_backend", fake_backend)
    assert (
        run_cli(
            ["--repo", str(repo), "generate", "--plant", "Iris", "--plantgen", str(repo / "plantc")]
        )
        == 0
    )
    pending = repo / "plant_illustrations/pending_review/IRIS"
    assert (pending / "openai-32.geometry.png").is_file()
    metadata = json.loads((pending / "openai-32.json").read_text())
    assert metadata["plantgen_sha256"]


def test_annotation_creates_a_new_reviewable_candidate(ready):
    repo, _, _ = ready
    image(repo / "old.png")
    prefix = ["--repo", str(repo)]
    assert (
        run_cli(
            prefix
            + [
                "import",
                "--plant",
                "Iris",
                "--candidate",
                "old",
                "--image",
                str(repo / "old.png"),
                "--provenance",
                "Owned",
            ]
        )
        == 0
    )
    layout = repo / "layout.json"
    layout.write_text(
        json.dumps(
            {"labels": [{"text": "Leaf", "x": 0.1, "y": 0.5, "target_x": 0.5, "target_y": 0.6}]}
        )
    )
    assert (
        run_cli(
            prefix
            + [
                "annotate",
                "--plant",
                "Iris",
                "--candidate",
                "old",
                "--output-candidate",
                "plate",
                "--layout",
                str(layout),
            ]
        )
        == 0
    )
    metadata = json.loads((repo / "plant_illustrations/pending_review/IRIS/plate.json").read_text())
    assert metadata["annotation"]["layout"]["labels"][0]["text"] == "Leaf"
    assert metadata["annotation"]["title"] == "Iris"
    assert metadata["annotation"]["font_sha256"] == generator.sha256_file(generator.DEFAULT_FONT)
    checklist = repo / "review.json"
    checklist.write_text(
        json.dumps(
            {
                **{k: "pass" for k in ORGANS},
                "style": "pass",
                "identity": "pass",
                "overall_suitability": "pass",
                "art_direction_standard": "pass",
            }
        )
    )
    assert (
        run_cli(
            prefix
            + [
                "approve",
                "--plant",
                "Iris",
                "--candidate",
                "plate",
                "--checklist",
                str(checklist),
                "--reviewer",
                "Reviewer",
                "--notes",
                "Compared labels and image against sources",
                "--rights-reviewer",
                "Rights reviewer",
                "--rights-basis",
                "Fixture rights",
            ]
        )
        == 0
    )
    approve_manifest(repo)
    assert "plant-iris" in load_plant_illustrations(repo)


def test_approved_asset_is_rendered_in_pdf(ready):
    from pypdf import PdfReader

    repo, _, _ = ready
    image(repo / "cover.png")
    image(repo / "old.png")
    (repo / "docs").mkdir(parents=True)
    for title, filename, _ in SOURCE_FILES:
        (repo / filename).write_text(
            "### Iris\nPlant text" if title == "Plant Registry" else "Text"
        )
    prefix = ["--repo", str(repo)]
    assert (
        run_cli(
            prefix
            + [
                "import",
                "--plant",
                "Iris",
                "--candidate",
                "old",
                "--image",
                str(repo / "old.png"),
                "--provenance",
                "Owned",
            ]
        )
        == 0
    )
    checklist = repo / "review.json"
    checklist.write_text(
        json.dumps(
            {
                **{k: "pass" for k in ORGANS},
                "style": "pass",
                "identity": "pass",
                "overall_suitability": "pass",
                "art_direction_standard": "pass",
            }
        )
    )
    assert (
        run_cli(
            prefix
            + [
                "approve",
                "--plant",
                "Iris",
                "--candidate",
                "old",
                "--checklist",
                str(checklist),
                "--reviewer",
                "Reviewer",
                "--notes",
                "Compared with references",
                "--rights-reviewer",
                "Rights reviewer",
                "--rights-basis",
                "Fixture rights",
            ]
        )
        == 0
    )
    approve_manifest(repo)
    pdf = build_pdf(repo)
    text = "\n".join(page.extract_text() for page in PdfReader(pdf).pages)
    assert "Scientific illustration asset: IRIS.png" in text
