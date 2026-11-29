import json
import shutil
from pathlib import Path

import pytest
from pypdf import PdfReader
from PIL import Image

from build_publications import (
    build_botanical_collection_pdf,
    build_directory_pdf,
    build_figure_collection_pdf,
    build_monthly_pdf,
)
from data_model import read_csv, validate_authoritative_registry
from illustration_assets import ORGANS, keyify, sha256_file, sha256_json


def test_authoritative_registry_counts_and_claim_links() -> None:
    result = validate_authoritative_registry(Path("."))
    assert result["plant_records"] == 137
    assert result["calendar_entries"] == 359
    assert result["claim_records"] >= 1


def test_claim_source_evidence_columns_are_aligned() -> None:
    claims = read_csv(Path("claims/CLAIM_SOURCES.csv"))
    kew_claim = next(claim for claim in claims if claim["claim_id"] == "arugula-identity-kew")

    assert kew_claim["evidence_type"] == "taxonomic-authority"
    assert kew_claim["geographic_applicability"] == "World; taxonomic authority"
    assert kew_claim["confidence"] == "partially_verified"
    assert kew_claim["status"] == "conflicting-evidence"
    assert kew_claim["notes"].startswith("POWO record is external")


def test_authoritative_registry_rejects_misaligned_claim_rows(tmp_path: Path) -> None:
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,category,latin_name,family\n"
        "plant-arugula,Arugula,vegetable,,\n",
        encoding="utf-8",
    )
    (tmp_path / "errington_calendar_entries.csv").write_text(
        "month,page_type,section,page_number,plant_text,plant_normalized,row_text\n"
        "MARCH,edibles,VEGETABLES,1,Arugula,ARUGULA,Arugula source row\n",
        encoding="utf-8",
    )
    claims_dir = tmp_path / "claims"
    claims_dir.mkdir()
    (claims_dir / "CLAIM_SOURCES.csv").write_text(
        "claim_id,claim_scope,plant_id,claim_text,source_title,url,status,access_date,page_or_section\n"
        "claim-1,plant,plant-arugula,Test claim,Test source,https://example.test,unreviewed,,,extra\n",
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="misaligned columns"):
        validate_authoritative_registry(tmp_path)


def test_three_publication_pdf_set(tmp_path: Path) -> None:
    shutil.copy("errington_calendar_entries.csv", tmp_path)
    shutil.copy("calendar_actions.csv", tmp_path)
    shutil.copy("plant_registry.csv", tmp_path)
    shutil.copy("plant_verification_register.csv", tmp_path)
    (tmp_path / "plant_illustrations").mkdir()
    shutil.copy(
        "plant_illustrations/illustration_manifest.csv",
        tmp_path / "plant_illustrations",
    )
    monthly = build_monthly_pdf(tmp_path)
    directory = build_directory_pdf(tmp_path)
    monthly_reader = PdfReader(str(monthly))
    for pdf, volume in ((monthly_reader, "Volume II"), (PdfReader(str(directory)), "Volume III")):
        cover = " ".join((pdf.pages[0].extract_text() or "").split())
        assert volume in cover
        assert "Errington and Central Vancouver Island" in cover
        assert "Publication information" in (pdf.pages[1].extract_text() or "")
    monthly_text = " ".join(
        " ".join((page.extract_text() or "").split()) for page in monthly_reader.pages
    )
    assert "Wk 3–4 (cold-tolerant)" in monthly_text
    assert "Direct sowing" in monthly_text
    reader = PdfReader(str(directory))
    assert reader.pages
    assert reader.metadata["/Title"] == "Errington Plant Directory — Verified Illustrations Pending"
    directory_text = " ".join(
        " ".join((page.extract_text() or "").split()) for page in reader.pages
    )
    assert "Unapproved concept art is withheld" in directory_text
    assert "Common-name index" in directory_text
    assert "Recorded scientific-name index" in directory_text
    assert "Subject index — registry categories" in directory_text
    assert (tmp_path / "reports/publication_page_maps/illustrated_plant_directory.json").is_file()
    page_map = json.loads(
        (tmp_path / "reports/publication_page_maps/illustrated_plant_directory.json").read_text(
            encoding="utf-8"
        )
    )
    assert sum(key.startswith("profile-plant-") for key in page_map) == 137
    assert all(
        isinstance(entry["page"], int) and entry["page"] > 0
        for key, entry in page_map.items()
        if key.startswith("profile-plant-")
    )
    assert len([
        annotation
        for page in reader.pages
        for annotation in page.get("/Annots", [])
        if annotation.get_object().get("/Subtype") == "/Link"
    ]) >= 137
    assert sum(len(page.images) for page in reader.pages) == 0


def test_approved_illustration_is_embedded_in_directory(tmp_path: Path) -> None:
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name,family\n"
        "plant-iris,Iris,Iris germanica,Iridaceae\n",
        encoding="utf-8",
    )
    (tmp_path / "plant_verification_register.csv").write_text(
        "plant_id,taxonomy_status,cultivar_status,illustration_status\n"
        "plant-iris,pending-verification,pending-verification,illustration-approved\n",
        encoding="utf-8",
    )
    illustrations = tmp_path / "plant_illustrations"
    illustrations.mkdir()
    (illustrations / "illustration_manifest.csv").write_text(
        "plant_id,filename,approval_status\nplant-iris,IRIS.png,approved\n",
        encoding="utf-8",
    )
    image_path = illustrations / "IRIS.png"
    Image.new("RGB", (200, 300), "white").save(image_path)
    evidence = {"plant_key": keyify("Iris"), "taxon_verified": True}
    checklist = {field: "pass" for field in ORGANS}
    checklist["style"] = checklist["identity"] = checklist["overall_suitability"] = "pass"
    metadata = {
        "schema_version": 1,
        "asset_id": keyify("Iris"),
        "file": image_path.name,
        "status": "human-reviewed-approved",
        "image_sha256": sha256_file(image_path),
        "evidence": evidence,
        "evidence_sha256": sha256_json(evidence),
        "review": {
            "reviewer": "Reviewer",
            "reviewed_at_utc": "2026-01-01T00:00:00Z",
            "notes": "Compared the candidate with cited references.",
            "checklist": checklist,
        },
    }
    image_path.with_suffix(".json").write_text(json.dumps(metadata), encoding="utf-8")

    directory = build_directory_pdf(tmp_path)
    reader = PdfReader(str(directory))
    assert reader.metadata["/Title"] == "Errington Illustrated Plant Directory"
    assert any(page.images for page in reader.pages)


def test_generated_collection_pdfs_exist(tmp_path: Path) -> None:
    shutil.copy("plant_registry.csv", tmp_path)
    shutil.copy("plant_verification_register.csv", tmp_path)
    shutil.copy("errington_calendar_entries.csv", tmp_path)
    (tmp_path / "plant_illustrations").mkdir()
    shutil.copy(
        "plant_illustrations/illustration_manifest.csv",
        tmp_path / "plant_illustrations",
    )
    shutil.copytree(
        "plant_illustrations/concept_candidates",
        tmp_path / "plant_illustrations" / "concept_candidates",
    )
    shutil.copytree(
        "educational_figures",
        tmp_path / "educational_figures",
    )
    botanical = build_botanical_collection_pdf(tmp_path)
    figures = build_figure_collection_pdf(tmp_path)
    assert len(PdfReader(str(botanical)).pages) >= 138
    assert len(PdfReader(str(figures)).pages) == 39
    assert sum(len(page.images) for page in PdfReader(str(botanical)).pages) == 0
    assert sum(len(page.images) for page in PdfReader(str(figures)).pages) == 0


def test_volumes_share_one_portrait_page_and_calendar_is_complete(tmp_path: Path) -> None:
    import csv

    from gardening.publishing import design
    from gardening.publishing.supporting_pdfs import (
        build_botanical_collection_pdf,
        build_figure_collection_pdf,
        build_monthly_pdf,
    )

    for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv"):
        shutil.copy(name, tmp_path)
    (tmp_path / "plant_illustrations").mkdir()
    shutil.copy("plant_illustrations/illustration_manifest.csv", tmp_path / "plant_illustrations")
    (tmp_path / "educational_figures").mkdir()
    shutil.copy("educational_figures/figure_manifest.csv", tmp_path / "educational_figures")
    for build in (build_monthly_pdf, build_botanical_collection_pdf, build_figure_collection_pdf):
        reader = PdfReader(str(build(tmp_path)))
        for page in reader.pages:
            assert (float(page.mediabox.width), float(page.mediabox.height)) == pytest.approx(design.BOOK_PAGE_SIZE, abs=0.5)
        assert reader.outline
    text = " ".join(" ".join((p.extract_text() or "").split()) for p in PdfReader(str(tmp_path / "Errington_Monthly_Gardening_Guide.pdf")).pages)
    rows = list(csv.DictReader(open("errington_calendar_entries.csv", encoding="utf-8")))
    assert len(rows) == 359
    snowdrops = [r for r in rows if r["plant_text"].lower().startswith("snowdrop")]
    assert {r["section"] for r in snowdrops} >= {"HARDY PERENNIALS", "BULBS & CORMS"}
    assert "Hardy Perennials" in text and "Bulbs & Corms" in text
    assert "Late Feb if ground" in text
    assert "[Bloom]" in text and "Source pictograms" in text


def test_shared_layout_whitespace_normalization_preserves_meaning_and_markdown_indent() -> None:
    from gardening.publishing.design import normalize_layout_text

    text = "- Parent\r\n  - Child  \r\n\r\n\r\nA  wrapped\tparagraph."
    assert normalize_layout_text(text) == "- Parent\n  - Child\n\nA wrapped paragraph."
