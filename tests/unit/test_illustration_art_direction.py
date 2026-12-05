import argparse
import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from PIL import Image

from gardening.illustrations.art_direction import (
    IllustrationSubject,
    SubjectKind,
    available_styles,
    build_prompt,
)
from gardening.illustrations.art_direction.style_references import load_style_reference
from gardening.illustrations.art_direction.style_validation import (
    StyleConfigurationError,
    load_style_configuration,
    validate_style_configuration,
)
from gardening.illustrations.commands import register as register_illustration_commands

ROOT = Path(__file__).resolve().parents[2]


def specimen(kind=SubjectKind.BOTANICAL_PLATE):
    return IllustrationSubject(
        name="Test specimen",
        accepted_name="Testa exemplaris L.",
        authority="L.",
        morphology={
            "leaf arrangement": "Leaves alternate, based on reviewed evidence",
            "flower structure": "",
        },
        kind=kind,
        uncertainty="Fruit structure has not been documented.",
    )


def test_styles_are_configured_and_share_print_constraints():
    config = load_style_configuration()

    assert config.style_version == "2.0.0"
    assert available_styles(config) == (
        "edwardian-field-journal",
        "edwardian-watercolour",
        "victorian-engraving",
    )
    prompts = {
        style_id: build_prompt(specimen(), style_id, configuration=config)
        for style_id in available_styles(config)
    }
    assert len(set(prompts.values())) == 3
    for prompt in prompts.values():
        assert "1536 x 2304 pixels" in prompt
        assert "300 DPI is metadata only" in prompt
        assert "Leaves alternate, based on reviewed evidence" in prompt
        assert "Fruit structure has not been documented." in prompt
        assert "Do not invent or infer undocumented botanical structures" in prompt
        assert "No generated lettering" in prompt
        assert "No unrelated plants, decorative objects" in prompt
        assert "Do not invent regional climate" in prompt
    assert "transparent watercolour" in prompts["edwardian-watercolour"]
    assert "cross-hatching" in prompts["victorian-engraving"]
    assert "field-sketch" in prompts["edwardian-field-journal"]


def test_prompt_rejects_missing_identity_or_morphology():
    with pytest.raises(ValueError, match="accepted_name"):
        build_prompt(
            IllustrationSubject(name="Plant", accepted_name="", morphology={"leaf": "alternate"})
        )
    with pytest.raises(ValueError, match="reviewed morphology"):
        build_prompt(IllustrationSubject(name="Plant", accepted_name="Planta test", morphology={}))
    with pytest.raises(StyleConfigurationError, match="Unknown illustration style"):
        build_prompt(specimen(), "modern-digital")


def test_invalid_stylesheet_fails_validation():
    data = copy.deepcopy(
        __import__("json").loads(
            (ROOT / "src/gardening/illustrations/art_direction/styles.json").read_text(
                encoding="utf-8"
            )
        )
    )
    data["shared"]["print"]["height"] = 2000
    with pytest.raises(StyleConfigurationError, match="2:3"):
        validate_style_configuration(data)


def test_generator_exposes_style_selection_without_provider_call():
    result = subprocess.run(
        [
            sys.executable,
            str(ROOT / "generate_illustrations.py"),
            "generate",
            "--help",
        ],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    assert "--style" in result.stdout
    assert "victorian-engraving" in result.stdout


def test_primary_cli_accepts_style_and_processing_commands():
    parser = argparse.ArgumentParser()
    commands = parser.add_subparsers(dest="command", required=True)
    register_illustration_commands(commands)
    args = parser.parse_args(
        [
            "batch",
            "--provider",
            "comfyui",
            "--workflow",
            "workflow.json",
            "--style",
            "victorian-engraving",
        ]
    )
    assert args.style == "victorian-engraving"
    assert args.workflow == Path("workflow.json")
    assert (
        parser.parse_args(
            [
                "refine",
                "ARUGULA",
                "candidate",
                "refined",
                "--provider",
                "comfyui",
                "--workflow",
                "workflow.json",
                "--instructions",
                "Improve line clarity.",
            ]
        ).instructions
        == "Improve line clarity."
    )
    assert (
        parser.parse_args(
            [
                "upscale",
                "ARUGULA",
                "candidate",
                "larger",
                "--provider",
                "comfyui",
                "--workflow",
                "workflow.json",
            ]
        ).output_candidate
        == "larger"
    )


def test_style_references_require_hash_bound_rights_metadata(tmp_path):
    image = tmp_path / "style.png"
    Image.new("RGB", (32, 32), (240, 230, 210)).save(image)
    manifest = {
        "schema_version": 1,
        "file": image.name,
        "image_sha256": hashlib.sha256(image.read_bytes()).hexdigest(),
        "creator": "Fixture owner",
        "source_url": "https://example.org/style",
        "license": "Owner permission",
        "permission_basis": "Written permission for AI style conditioning",
        "rights_verified_by": "Fixture reviewer",
        "rights_verified_at": "2026-01-01",
        "ai_input_permitted": True,
        "visual_scope": "style-only",
    }
    rights_path = image.with_suffix(image.suffix + ".style.json")
    rights_path.write_text(json.dumps(manifest))

    rights = load_style_reference(image)
    assert rights["image_sha256"] == manifest["image_sha256"]
    assert rights["visual_scope"] == "style-only"
    assert rights["ai_input_permitted"] is True
    manifest["ai_input_permitted"] = False
    rights_path.write_text(json.dumps(manifest))
    with pytest.raises(ValueError, match="permit AI input"):
        load_style_reference(image)
