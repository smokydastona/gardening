from __future__ import annotations

import csv
import hashlib
import json
import shutil
from datetime import date, timedelta
from pathlib import Path

import pytest

from gardening.validation import calendar_audit, climate_audit

ROOT = Path(__file__).resolve().parents[2]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_calendar_audit_counts_and_never_verifies_or_edits_source(tmp_path):
    sources = [
        ROOT / name
        for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv")
    ]
    before = [_sha(p) for p in sources]
    result = calendar_audit.audit(ROOT)
    assert result["summary"]["entries"] == 359 and result["summary"]["grouped_rows"] == 158
    assert result["summary"]["reviewed"] == 0 and result["summary"]["verified"] == 0
    assert {r["layer3_verified_recommendation"] for r in result["layers"]} == {"NOT_VERIFIED"}
    assert {r["layer4_errington_recommendation"] for r in result["layers"]} == {"NOT_ESTABLISHED"}
    assert [_sha(p) for p in sources] == before


def test_calendar_audit_splits_grouped_rows_and_rejects_misalignment(tmp_path):
    assert calendar_audit.members("Kale, Chard & Beet (all types)") == ["Kale", "Chard", "Beet"]
    for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv"):
        (tmp_path / name).write_text((ROOT / name).read_text(encoding="utf-8"), encoding="utf-8")
    lines = (tmp_path / "calendar_actions.csv").read_text(encoding="utf-8").splitlines()
    (tmp_path / "calendar_actions.csv").write_text("\n".join(lines[:-1]) + "\n", encoding="utf-8")
    with pytest.raises(ValueError):
        calendar_audit.audit(tmp_path)


def test_calendar_review_register_is_complete_but_never_promotes_unreviewed_entries(tmp_path):
    for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    summary = calendar_audit.write(tmp_path)
    result = calendar_audit.validate_review_register(tmp_path)
    assert summary["entries"] == 359
    assert result["errors"] == []
    assert result["summary"]["entries"] == 359
    assert result["summary"]["unresolved"] == 359
    assert result["summary"]["verified"] == 0
    assert result["summary"]["approved_for_publication"] == 0
    assert result["summary"]["missing_source_evidence"] == 359
    assert result["summary"]["ready"] is False
    register = list(
        csv.DictReader(
            (tmp_path / calendar_audit.OUT_DIR / "CALENDAR_REVIEW_REGISTER.csv").open(
                encoding="utf-8"
            )
        )
    )
    assert len(register) == 359
    assert {row["reviewer_status"] for row in register} == {"PENDING"}
    assert {row["publication_status"] for row in register} == {"WITHHELD_UNVERIFIED"}


def test_calendar_audit_preserves_existing_review_register_even_if_invalid(tmp_path):
    for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    calendar_audit.write(tmp_path)
    path = tmp_path / calendar_audit.OUT_DIR / "CALENDAR_REVIEW_REGISTER.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    rows[0]["decision_rationale"] = "Review in progress; preserve this finding."
    rows[0]["review_date"] = "invalid"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=calendar_audit.REVIEW_FIELDS, lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)
    before = path.read_bytes()

    calendar_audit.write(tmp_path)

    assert path.read_bytes() == before
    result = calendar_audit.validate_review_register(tmp_path)
    assert any("review_date must be a valid ISO date" in error for error in result["errors"])


def test_calendar_source_text_audit_hash_binds_rows_and_flags_transcription_differences(tmp_path):
    shutil.copyfile(
        ROOT / "errington_calendar_entries.csv", tmp_path / "errington_calendar_entries.csv"
    )
    shutil.copyfile(ROOT / calendar_audit.SOURCE_PDF, tmp_path / calendar_audit.SOURCE_PDF)

    summary = calendar_audit.write_source_text_audit(tmp_path)

    assert summary["entries"] == 359
    assert summary["matched"] == 356
    assert summary["requires_page_review"] == 3
    rows = list(
        csv.DictReader(
            (tmp_path / calendar_audit.OUT_DIR / "CALENDAR_SOURCE_TEXT_CHECK.csv").open(
                encoding="utf-8"
            )
        )
    )
    by_id = {row["entry_id"]: row for row in rows}
    assert {
        by_id[entry_id]["text_layer_status"] for entry_id in ("CAL-0061", "CAL-0074", "CAL-0320")
    } == {"REQUIRES_PAGE_REVIEW"}
    assert len({row["source_pdf_sha256"] for row in rows}) == 1
    assert {row["text_layer_status"] for row in rows} == {"MATCHED", "REQUIRES_PAGE_REVIEW"}


def test_calendar_source_text_audit_extracts_each_reused_page_only_once(tmp_path, monkeypatch):
    source_path = tmp_path / calendar_audit.SOURCE_PDF
    source_path.write_bytes(b"synthetic pdf payload")
    with (tmp_path / "errington_calendar_entries.csv").open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=("page_number", "row_text"))
        writer.writeheader()
        writer.writerows(
            {"page_number": "1", "row_text": f"entry {index}"}
            for index in range(3)
        )

    class Page:
        extraction_count = 0

        def extract_text(self):
            self.extraction_count += 1
            return "entry 0 entry 1 entry 2"

    page = Page()

    class Reader:
        pages = [page]

        def __init__(self, _path):
            pass

    monkeypatch.setattr(calendar_audit, "PdfReader", Reader)
    result = calendar_audit.source_text_audit(tmp_path)

    assert result["summary"]["matched"] == 3
    assert page.extraction_count == 1


def test_reconstructed_transcriptions_preserve_originals_and_fix_checked_cells(tmp_path):
    shutil.copyfile(
        ROOT / "errington_calendar_entries.csv", tmp_path / "errington_calendar_entries.csv"
    )
    shutil.copyfile(ROOT / calendar_audit.SOURCE_PDF, tmp_path / calendar_audit.SOURCE_PDF)
    (tmp_path / "data").mkdir()
    shutil.copyfile(
        ROOT / "data/calendar_transcription_corrections.json",
        tmp_path / "data/calendar_transcription_corrections.json",
    )
    before = _sha(tmp_path / "errington_calendar_entries.csv")
    summary = calendar_audit.write_reconstructed_transcriptions(tmp_path)
    rows = list(
        csv.DictReader(
            (tmp_path / calendar_audit.OUT_DIR / "CALENDAR_RECONSTRUCTED_TRANSCRIPTIONS.csv").open(
                encoding="utf-8"
            )
        )
    )
    by_id = {row["entry_id"]: row for row in rows}
    assert summary == {"entries": 359, "preliminary_corrections": 4}
    assert _sha(tmp_path / "errington_calendar_entries.csv") == before
    assert "❄" in by_id["CAL-0061"]["reconstructed_direct_sow_or_transplant"]
    assert by_id["CAL-0074"]["reconstructed_section"] == "LEGUMES"
    assert by_id["CAL-0074"]["original_plant_text"] == "LEGUMES Peas"
    assert "All dormant underground" in by_id["CAL-0319"]["reconstructed_harvest_bloom_action"]
    assert by_id["CAL-0320"]["reconstructed_plant_text"] == "Stored Dahlia tubers / Gladiolus corms"
    assert {row["horticultural_status"] for row in rows} == {"NOT_ASSESSED_BY_RECONSTRUCTION"}


def test_reconstruction_rejects_stale_pdf_and_changed_original(tmp_path):
    shutil.copyfile(
        ROOT / "errington_calendar_entries.csv", tmp_path / "errington_calendar_entries.csv"
    )
    shutil.copyfile(ROOT / calendar_audit.SOURCE_PDF, tmp_path / calendar_audit.SOURCE_PDF)
    (tmp_path / "data").mkdir()
    path = tmp_path / "data/calendar_transcription_corrections.json"
    corrections = json.loads((ROOT / "data/calendar_transcription_corrections.json").read_text())
    corrections["corrections"][0]["changes"]["direct_sow_or_transplant"]["from"] = "stale"
    path.write_text(json.dumps(corrections), encoding="utf-8")
    with pytest.raises(ValueError, match="original value mismatch"):
        calendar_audit.reconstruct_transcriptions(tmp_path)
    corrections["source_pdf_sha256"] = "0" * 64
    path.write_text(json.dumps(corrections), encoding="utf-8")
    with pytest.raises(ValueError, match="PDF SHA-256"):
        calendar_audit.reconstruct_transcriptions(tmp_path)


def test_calendar_review_register_detects_duplicates_invalid_dates_and_unsupported_approval(
    tmp_path,
):
    for name in ("errington_calendar_entries.csv", "calendar_actions.csv", "plant_registry.csv"):
        shutil.copyfile(ROOT / name, tmp_path / name)
    calendar_audit.write(tmp_path)
    path = tmp_path / calendar_audit.OUT_DIR / "CALENDAR_REVIEW_REGISTER.csv"
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
        fields = rows[0].keys()
    rows[0]["recommended_date_start"] = "2025-02-31"
    rows[0]["decision"] = "APPROVED"
    rows[0]["publication_status"] = "APPROVED"
    rows[0]["reviewer_status"] = "REVIEWED"
    rows[0]["reviewer_identity"] = "Example Reviewer"
    rows[0]["review_date"] = "2025-01-02"
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    result = calendar_audit.validate_review_register(tmp_path)
    joined = "\n".join(result["errors"])
    assert "recommended_date_start must be a valid ISO date" in joined
    assert "publication requires explicit source-supported claims" in joined
    assert result["summary"]["ready"] is False
    rows[1]["calendar_entry_id"] = rows[0]["calendar_entry_id"]
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    assert "Duplicate calendar_entry_id" in "\n".join(
        calendar_audit.validate_review_register(tmp_path)["errors"]
    )


def _write_daily(relay: Path, request: str, climate_id: str, rows: list[dict]) -> None:
    folder = relay / request
    folder.mkdir(parents=True)
    body = {"features": [{"properties": {"CLIMATE_IDENTIFIER": climate_id, **row}} for row in rows]}
    (folder / "001.body").write_text(json.dumps(body), encoding="utf-8")
    index = {
        "generated_at_utc": "2026-11-29T00:00:00+00:00",
        "results": [
            {
                "fetch_status": "OK",
                "url": "https://x/collections/climate-daily/items?f=json",
                "body_file": "001.body",
            }
        ],
    }
    (folder / "index.json").write_text(json.dumps(index), encoding="utf-8")


def _synthetic_year(
    year: int, last_spring: date, first_autumn: date, drop_spring: bool = False
) -> list[dict]:
    rows = []
    day = date(year, 1, 1)
    while day <= date(year, 12, 31):
        if drop_spring and day.month <= 7 and day.day % 2:
            tmin = None
        elif day <= last_spring or day >= first_autumn:
            tmin = -1.0
        else:
            tmin = 6.0
        rows.append({"LOCAL_DATE": f"{day.isoformat()} 00:00:00", "MIN_TEMPERATURE": tmin})
        day += timedelta(days=1)
    return rows


def test_frost_statistics_use_only_adequately_covered_years():
    days = {}
    for year in range(2010, 2022):
        rows = _synthetic_year(year, date(year, 4, 10 + year % 5), date(year, 10, 20))
        if year == 2021:
            rows = _synthetic_year(year, date(year, 6, 1), date(year, 10, 20), drop_spring=True)
        for row in rows:
            days[date.fromisoformat(row["LOCAL_DATE"][:10])] = {"CLIMATE_IDENTIFIER": "T", **row}
    per_year = climate_audit.frost_years(days, 0.0)
    assert 2021 not in per_year or "last_spring" not in per_year[2021]
    assert sorted(y for y, r in per_year.items() if "last_spring" in r) == list(range(2010, 2021))
    rows = climate_audit.frost_rows("T", "SYNTH", days)
    by = {(r["threshold_c"], r["window"], r["metric"]): r for r in rows}
    key = (0.0, "all_available", "last_spring_frost_p50")
    assert by[key]["n_years"] == 11 and by[key]["low_sample_warning"] == "no"
    assert by[(0.0, "2011_onward", "last_spring_frost_p50")]["n_years"] == 10
    assert by[(0.0, "all_available", "p_frost_on_or_after_05-01")]["value"] == 0.0


def test_climate_loader_reads_relay_bodies_and_distance_is_geodesic(tmp_path):
    rows = [{"LOCAL_DATE": "2020-01-01 00:00:00", "MIN_TEMPERATURE": -3.0}]
    _write_daily(tmp_path / "relay", "req-a", "STN1", rows)
    daily, sources = climate_audit.load_daily(tmp_path / "relay")
    assert daily["STN1"][date(2020, 1, 1)]["MIN_TEMPERATURE"] == -3.0 and sources["STN1"] == "req-a"
    assert climate_audit.retrieval_date(tmp_path / "relay") == date(2026, 11, 29)
    assert climate_audit.haversine_km(climate_audit.ERRINGTON, climate_audit.ERRINGTON) == 0
    assert 5 < climate_audit.haversine_km(climate_audit.ERRINGTON, (49.33722, -124.39389)) < 7


def test_committed_station_inventory_flags_discontinued_stations_and_keeps_locality_caveat():
    rows = list(
        csv.DictReader(
            (ROOT / "reports/VANCOUVER_ISLAND_CLIMATE_STATIONS.csv").open(encoding="utf-8")
        )
    )
    by_name = {r["station_name"]: r for r in rows}
    assert by_name["COOMBS"]["operating_at_retrieval"] == "no"
    assert by_name["QUALICUM BEACH AIRPORT"]["operating_at_retrieval"] == "YES"
    frost = list(
        csv.DictReader((ROOT / "reports/ERRINGTON_FROST_STATISTICS.csv").open(encoding="utf-8"))
    )
    assert frost and all(r["low_sample_warning"] in {"YES", "no"} for r in frost)


def test_climate_publication_decisions_are_recorded_and_reader_text_follows_them():
    from pathlib import Path

    root = Path(__file__).resolve().parents[2]
    decisions = (root / "docs/CLIMATE_PUBLICATION_DECISIONS.md").read_text(encoding="utf-8")
    assert "Canadian Plant Hardiness Zone 8a" in decisions and "not independent" in decisions
    assert "map edition" in decisions and "CWHdm1" in decisions
    assert "never" in decisions.lower() and "Errington average" in decisions
    guide = (root / "src/gardening/publishing/content.py").read_text(encoding="utf-8")
    assert (
        "baseline is Canadian Plant Hardiness Zone 8a" in guide
        and "remains unresolved" not in guide
    )
    assert "provisional planning dates" in (root / "README.md").read_text(encoding="utf-8")
