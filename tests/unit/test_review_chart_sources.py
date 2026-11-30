import csv
import hashlib
import json

import pytest

from review_chart_sources import build_report


def fixture_inputs(root):
    with (root / "plant_registry.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=["display_name"])
        writer.writeheader()
        writer.writerow({"display_name": "Carrots"})
    summary = {
        "months": ["JAN"],
        "rows": [
            {"text": "CARROTS", "normalized": "CARROTS", "x1": 1, "y1": 2, "x2": 3, "y2": 4},
            {"text": "CARROTS", "normalized": "CARROTS", "x1": 1, "y1": 5, "x2": 3, "y2": 6},
            {"text": "GARBLED", "normalized": "GARBLED", "x1": 1, "y1": 8, "x2": 3, "y2": 9},
        ],
    }
    for chart, name in [
        ("Planting Calander-Crops.png", "crop_calendar_summary.json"),
        ("Planting Calander-Ornamentals.png", "ornamental_calendar_summary.json"),
    ]:
        (root / chart).write_bytes(b"chart")
        (root / name).write_text(json.dumps(summary), encoding="utf-8")
    sources = root / "sources"
    sources.mkdir()
    body = b"<script>carrots</script><p>Carrots can be sown in spring.</p>"
    (sources / "source.html").write_bytes(body)
    manifest = {
        "results": [
            {
                "status": "captured",
                "source_id": "test",
                "snapshot": "source.html",
                "content_type": "text/html",
                "sha256": hashlib.sha256(body).hexdigest(),
                "final_url": "https://example.test/",
                "accessed_at_utc": "2026-11-28T00:00:00+00:00",
            },
            {"status": "error", "source_id": "missing", "error": "HTTP 404"},
        ]
    }
    (sources / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return sources


def test_review_finds_mentions_but_never_verifies_timing(tmp_path):
    sources = fixture_inputs(tmp_path)
    report = build_report(tmp_path, sources)
    rows = report["charts"][0]["rows"]
    assert rows[0]["source_mentions"][0]["matching_lines"] == ["Carrots can be sown in spring."]
    assert rows[0]["verification_status"] == "REQUIRES_HUMAN_REVIEW"
    assert "duplicate_ocr_name" in rows[0]["flags"]
    assert "timing_not_verified" in rows[0]["flags"]
    assert "registry_name_unresolved" in rows[2]["flags"]
    assert report["source_failures"] == [{"source_id": "missing", "error": "HTTP 404"}]


def test_review_rejects_modified_snapshot(tmp_path):
    sources = fixture_inputs(tmp_path)
    (sources / "source.html").write_text("modified", encoding="utf-8")
    with pytest.raises(ValueError, match="hash mismatch"):
        build_report(tmp_path, sources)


def test_review_retains_match_late_in_long_source_line(tmp_path):
    sources = fixture_inputs(tmp_path)
    body = ("<p>" + "x " * 400 + "Carrots are mentioned here.</p>").encode()
    (sources / "source.html").write_bytes(body)
    manifest_path = sources / "manifest.json"
    manifest = json.loads(manifest_path.read_text())
    manifest["results"][0]["sha256"] = hashlib.sha256(body).hexdigest()
    manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
    report = build_report(tmp_path, sources)
    line = report["charts"][0]["rows"][0]["source_mentions"][0]["matching_lines"][0]
    assert "Carrots" in line
    assert len(line) <= 500
