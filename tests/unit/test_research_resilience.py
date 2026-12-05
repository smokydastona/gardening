from __future__ import annotations

import hashlib
import json

from gardening.research import campaign


class ProviderClient:
    def __init__(self):
        self.calls = []
        self.fail = True

    def get(self, url, *, provider, refresh=False):
        self.calls.append((provider, refresh))
        bodies = {
            "GBIF": {"usageKey": 42, "scientificName": "Example planta"},
            "ITIS": {"scientificNames": []},
            "iNaturalist": {"results": []},
            "Crossref": {"message": {"items": []}},
            "OpenAlex": {"results": []},
        }
        body = b"invalid JSON" if provider == "ITIS" and self.fail else json.dumps(bodies[provider]).encode()
        return {
            "provider": provider, "status": 200, "request_url": url,
            "body": body, "retrieved_at_utc": "2026-12-01T00:00:00+00:00",
            "response_sha256": hashlib.sha256(body).hexdigest(),
            "error_class": "", "error": "", "cache": "refreshed",
        }


def test_recovery_retries_only_failed_providers_and_preserves_audit(tmp_path, monkeypatch):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name\nplant-example,Example,Example planta\n"
    )
    client = ProviderClient()
    monkeypatch.setattr(campaign, "ResearchClient", lambda *a, **k: client)
    first = campaign.run_campaign(tmp_path)
    assert len(first["failed_requests"]) == 1
    record_path = tmp_path / "research/candidate_records/plant-example.json"
    original = json.loads(record_path.read_text())

    client.fail = False
    client.calls.clear()
    resumed = campaign.run_campaign(
        tmp_path, resume_run_id=first["run_id"], retry_failed=True,
    )
    assert client.calls == [("ITIS", True)]
    assert resumed["failed_requests"] == []
    current = json.loads(record_path.read_text())
    assert current["providers"]["GBIF"] == original["providers"]["GBIF"]
    assert current["candidate_sources"] == original["candidate_sources"]
    checkpoint = json.loads((tmp_path / resumed["checkpoint"]).read_text())
    assert checkpoint["failure_history"][0]["error_class"] == "schema_error"
    assert checkpoint["completed_plant_ids"] == ["plant-example"]
    assert current["candidate_only"] is True
    assert not (tmp_path / "botanical_evidence").exists()


def test_failed_only_selection_stays_stable_as_batches_recover(tmp_path, monkeypatch):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name\n"
        "plant-one,One,Example one\nplant-two,Two,Example two\n"
    )
    directory = tmp_path / "research/candidate_records"
    directory.mkdir(parents=True)
    for plant_id in ("plant-one", "plant-two"):
        (directory / f"{plant_id}.json").write_text(json.dumps({
            "providers": {"ITIS": {"error_class": "schema_error"}},
        }))
    client = ProviderClient()
    client.fail = False
    monkeypatch.setattr(campaign, "ResearchClient", lambda *a, **k: client)
    first = campaign.run_campaign(tmp_path, mode="failed_only", batch_size=1)
    second = campaign.run_campaign(
        tmp_path, mode="failed_only", batch_size=1, batch_index=1,
        resume_run_id=first["run_id"],
    )
    assert second["completed_plant_ids"] == ["plant-one", "plant-two"]


def test_campaign_level_failure_is_pending_and_recoverable(tmp_path, monkeypatch):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name\nplant-example,Example,Example planta\n"
    )
    monkeypatch.setattr(campaign, "ResearchClient", lambda *a, **k: ProviderClient())
    original = campaign._plant_result

    def fail(*args, **kwargs):
        raise ValueError("malformed provider payload")

    monkeypatch.setattr(campaign, "_plant_result", fail)
    first = campaign.run_campaign(tmp_path)
    assert first["failed_requests"][0]["provider"] == "campaign"
    monkeypatch.setattr(campaign, "_plant_result", original)
    resumed = campaign.run_campaign(
        tmp_path, resume_run_id=first["run_id"], retry_failed=True,
    )
    assert resumed["failed_requests"][0]["provider"] == "ITIS"


def test_corrupt_candidate_recovery_logs_the_loss_and_retrieves_new_metadata(tmp_path, monkeypatch, caplog):
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name\nplant-example,Example,Example planta\n"
    )
    directory = tmp_path / "research/candidate_records"
    directory.mkdir(parents=True)
    (directory / "plant-example.json").write_text("not JSON")
    client = ProviderClient()
    client.fail = False
    monkeypatch.setattr(campaign, "ResearchClient", lambda *a, **k: client)
    result = campaign.run_campaign(tmp_path, mode="failed_only")
    assert result["failed_requests"] == []
    assert len(client.calls) == 5
    checkpoint = json.loads((tmp_path / result["checkpoint"]).read_text())
    assert checkpoint["failure_history"][0]["error_class"] == "invalid_previous_record"
    assert "cannot reuse previous candidate record" in caplog.text
