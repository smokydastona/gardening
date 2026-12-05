from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from gardening.cli import main
from gardening.research.archive import archive_source, validate_archive
from gardening.research.assessment import _assessment_source
from gardening.research.capture import capture_source
from gardening.research.client import ResearchClient
from gardening.research.exceptions import ResearchRequestError

URL = "https://powo.science.kew.org/taxon/fixture"
RIGHTS = {
    "redistribution_permitted": True,
    "license": "Fixture licence",
    "license_url": "https://example.test/terms",
    "attribution": "Fixture publisher",
    "basis": "Fixture terms permit repository redistribution",
}


class FixtureResponse:
    headers = {"Content-Type": "text/html; charset=utf-8"}

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def getcode(self):
        return 200

    def geturl(self):
        return URL

    def read(self, size):
        return b"<h1>Example planta</h1><p>Leaves alternate</p>"[:size]


def setup_repo(repo):
    index = repo / "research/archive/index.json"
    index.parent.mkdir(parents=True)
    index.write_text('{"schema_version": 1, "records": []}\n')
    client = ResearchClient(
        repo / "build/research/http-cache", opener=lambda *a, **k: FixtureResponse(),
        minimum_interval=0,
    )
    source = capture_source(
        repo, client, source_id="fixture", title="Example record", url=URL,
        record_locator="Example planta",
    )
    return source


def test_archive_survives_without_capture_cache_and_exports_dossier_source(tmp_path, capsys):
    source = setup_repo(tmp_path)
    entry = archive_source(tmp_path, source, RIGHTS)
    assert entry["source"]["snapshot_path"].startswith("research/archive/objects/")
    (tmp_path / source["snapshot_path"]).unlink()
    assert validate_archive(tmp_path) == [entry]
    checked, record = _assessment_source(tmp_path, entry["source"], "Example planta")
    assert checked["accepted"]
    assert "Leaves alternate" in record["_raw_text"]
    assert main(["--repo", str(tmp_path), "research", "archive", "list",
                 "--source-id", "fixture"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result[0]["source"] == entry["source"]
    assert result[0]["source"]["accessed_at"] == source["accessed_at"]
    assert result[0]["redistribution"] == RIGHTS


def test_archive_cli_promotes_record_with_explicit_rights(tmp_path, capsys):
    source = setup_repo(tmp_path)
    record = tmp_path / "build/research/source-captures/fixture.json"
    record.write_text(json.dumps(source))
    assert main([
        "--repo", str(tmp_path), "research", "archive", "add",
        "--record", str(record.relative_to(tmp_path)),
        "--license", RIGHTS["license"], "--license-url", RIGHTS["license_url"],
        "--attribution", RIGHTS["attribution"], "--rights-basis", RIGHTS["basis"],
    ]) == 0
    printed = json.loads(capsys.readouterr().out)
    assert printed == validate_archive(tmp_path)[0]["source"]


def test_archive_rejects_missing_rights_or_changed_snapshot(tmp_path):
    source = setup_repo(tmp_path)
    with pytest.raises(ValueError, match="permission"):
        archive_source(tmp_path, source, {**RIGHTS, "redistribution_permitted": False})
    assert validate_archive(tmp_path) == []
    (tmp_path / source["snapshot_path"]).write_text("changed")
    with pytest.raises(ValueError, match="hash"):
        archive_source(tmp_path, source, RIGHTS)
    assert validate_archive(tmp_path) == []


def test_archive_refuses_concurrent_promotion(tmp_path):
    source = setup_repo(tmp_path)
    lock = tmp_path / "build/research/archive.lock"
    lock.mkdir()
    with pytest.raises(ValueError, match="locked"):
        archive_source(tmp_path, source, RIGHTS)
    assert validate_archive(tmp_path) == []
    assert lock.is_dir()


def test_archive_detects_changed_missing_or_unindexed_objects(tmp_path):
    source = setup_repo(tmp_path)
    entry = archive_source(tmp_path, source, RIGHTS)
    path = tmp_path / entry["source"]["snapshot_path"]
    original = path.read_bytes()
    path.write_text("changed")
    with pytest.raises(ValueError, match="hash"):
        validate_archive(tmp_path)
    path.unlink()
    with pytest.raises(ValueError, match="missing"):
        validate_archive(tmp_path)
    path.write_bytes(original)
    (path.parent / "unindexed.txt").write_text("unexpected")
    with pytest.raises(ValueError, match="Unindexed"):
        validate_archive(tmp_path)


def test_archive_preserves_versions_and_rejects_metadata_replacement(tmp_path):
    source = setup_repo(tmp_path)
    first = archive_source(tmp_path, source, RIGHTS)
    assert archive_source(tmp_path, source, RIGHTS) == first
    with pytest.raises(ValueError, match="different metadata"):
        archive_source(tmp_path, source, {**RIGHTS, "basis": "different claim"})
    assert len(validate_archive(tmp_path)) == 1


def test_archive_never_promotes_failed_or_search_results(tmp_path):
    source = setup_repo(tmp_path)
    for changed in (
        {"http_status": 403},
        {"url": "https://powo.science.kew.org/search?name=example",
         "final_url": "https://powo.science.kew.org/search?name=example"},
        {"retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
         "accessed_at": "2000-01-01"},
    ):
        with pytest.raises(ValueError):
            archive_source(tmp_path, {**source, **changed}, RIGHTS)
        assert validate_archive(tmp_path) == []


def test_archive_does_not_depend_on_network_cache(tmp_path):
    source = setup_repo(tmp_path)
    entry = archive_source(tmp_path, source, RIGHTS)
    client = ResearchClient(tmp_path / "empty-cache")
    with pytest.raises(ResearchRequestError, match="offline_cache_miss"):
        client.get(URL, provider="Kew POWO", offline=True)
    assert Path(tmp_path / entry["source"]["snapshot_path"]).is_file()
    assert validate_archive(tmp_path) == [entry]
