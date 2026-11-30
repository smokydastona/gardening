import json
from pathlib import Path

import pytest
from PIL import Image

from gardening.figures.diagrams import DiagramError, render


def fixture_spec():
    return {
        "figure_id": "TEST-FIGURE",
        "title": "Synthetic sequence",
        "caption": "Test-only diagram content.",
        "alt_text": "Two synthetic stages connected in sequence.",
        "chapter": "Test chapter",
        "kind": "sequence",
        "items": [
            {"label": "Stage A", "detail": "First test stage."},
            {"label": "Stage B", "detail": "Second test stage."},
        ],
        "sources": [
            {
                "title": "Test source",
                "url": "https://example.org/source",
                "claim": "This fixture is not a scientific source.",
                "review_status": "search_result_only_fetch_blocked",
            }
        ],
    }


def test_educational_figure_uses_shared_art_direction_and_print_metadata(tmp_path):
    output = tmp_path / "figure.png"
    sidecar = render(fixture_spec(), output, "victorian-engraving")

    assert sidecar["status"] == "candidate-pending-review"
    assert sidecar["sources_complete"] is False
    assert sidecar["source_review_status"] == "search_result_only_or_pending"
    assert sidecar["art_direction"]["style_id"] == "victorian-engraving"
    assert sidecar["art_direction"]["configuration_sha256"]
    assert sidecar["dpi_metadata"] == [300, 300]
    with Image.open(output) as image:
        assert image.getpixel((0, 0)) == (240, 230, 210)
        assert image.info["dpi"][0] == pytest.approx(300, abs=1)
        assert image.size == (2400, 1600)
    assert (
        json.loads(output.with_suffix(".json").read_text())["image_sha256"]
        == sidecar["image_sha256"]
    )


def test_educational_figure_rejects_unknown_style(tmp_path):
    with pytest.raises(ValueError, match="Unknown illustration style"):
        render(fixture_spec(), tmp_path / "figure.png", "modern")


def test_source_cannot_be_marked_reviewed_without_evidence_and_reviewer():
    spec = fixture_spec()
    spec["sources"][0]["review_status"] = "reviewed"
    from gardening.figures.diagrams import validate

    with pytest.raises(DiagramError, match="verbatim evidence, page or section"):
        validate(spec)


def test_reviewed_source_requires_location_and_iso_date():
    from gardening.figures.diagrams import validate

    spec = fixture_spec()
    spec["sources"][0].update(
        review_status="reviewed",
        verbatim_evidence="Synthetic quotation",
        reviewed_by="Test reviewer",
        reviewed_on="2026-01-01",
    )
    with pytest.raises(DiagramError, match="page or section"):
        validate(spec)
    spec["sources"][0]["page_or_section"] = "Example section"
    spec["sources"][0]["reviewed_on"] = "not-a-date"
    with pytest.raises(DiagramError, match="ISO date"):
        validate(spec)
    spec["sources"][0]["reviewed_on"] = "2026-01-01"
    validate(spec)


def test_mulch_candidate_shows_material_in_contact_with_soil(tmp_path):
    spec_path = Path("educational_figures/diagrams/specs/production_specs.json")
    spec = next(
        figure
        for figure in json.loads(spec_path.read_text(encoding="utf-8"))["figures"]
        if figure["figure_id"] == "FIG-014"
    )
    output = tmp_path / "FIG-014.png"
    render(spec, output)
    with Image.open(output) as image:
        assert image.getpixel((500, 895)) == (211, 183, 132)
        assert image.getpixel((500, 905)) == (177, 143, 103)


def test_complete_figure_inventory_has_valid_candidate_specs():
    from gardening.figures.diagrams import validate

    spec_dir = Path("educational_figures/diagrams/specs")
    specs = json.loads((spec_dir / "production_specs.json").read_text(encoding="utf-8"))["figures"]
    specs.extend(
        json.loads((spec_dir / "extended_specs.json").read_text(encoding="utf-8"))["figures"]
    )
    assert len(specs) == 57
    assert [spec["figure_id"] for spec in specs] == [f"FIG-{number:03d}" for number in range(1, 58)]
    for spec in specs:
        validate(spec)


def test_extended_site_map_and_field_record_figures_render_as_candidates(tmp_path):
    spec_dir = Path("educational_figures/diagrams/specs")
    specs = json.loads((spec_dir / "extended_specs.json").read_text(encoding="utf-8"))["figures"]
    selected = [spec for spec in specs if spec["figure_id"] in {"FIG-038", "FIG-044"}]
    assert {spec["kind"] for spec in selected} == {"site_map", "field_record"}

    for spec in selected:
        output = tmp_path / f"{spec['figure_id']}.png"
        sidecar = render(spec, output)
        assert sidecar["status"] == "candidate-pending-review"
        assert sidecar["publication_eligible"] is False
        assert sidecar["source_review_status"] == "search_result_only_or_pending"
        with Image.open(output) as image:
            assert image.size == (2400, 1600)
            assert image.info["dpi"][0] == pytest.approx(300, abs=1)
