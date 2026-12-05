from __future__ import annotations

import hashlib

import pytest

from gardening.research.capture import capture_source


class Client:
    def __init__(self, *, status=200, final_url="https://powo.science.kew.org/taxon/1"):
        self.response = {
            "status": status,
            "final_url": final_url,
            "body": b"<h1>Example planta</h1><p>Leaves alternate</p>",
            "content_type": "text/html; charset=utf-8",
            "retrieved_at_utc": "2026-12-05T00:00:00+00:00",
            "response_sha256": hashlib.sha256(
                b"<h1>Example planta</h1><p>Leaves alternate</p>"
            ).hexdigest(),
            "error_class": "dns_error" if status is None else "",
        }

    def get(self, url, *, provider, accept):
        assert provider == "Kew POWO"
        assert accept == "text/html,application/json"
        return self.response


def test_capture_records_exact_source_and_hash(tmp_path):
    source = capture_source(
        tmp_path, Client(), source_id="kew-1", title="Example species profile",
        url="https://powo.science.kew.org/taxon/1", record_locator="Example planta",
    )
    snapshot = tmp_path / source["snapshot_path"]
    assert hashlib.sha256(snapshot.read_bytes()).hexdigest() == source["sha256"]
    assert source["publisher"] == "Kew POWO"
    assert source["adapter"] == "quoted_evidence_v1"
    assert source["review_status"] == "automated_source_capture_unassessed_claims"
    assert source["accessed_at"] == "2026-12-05"


def test_capture_cache_does_not_advance_original_access_date(tmp_path):
    client = Client()
    client.response["retrieved_at_utc"] = "2026-11-01T00:00:00+00:00"
    source = capture_source(
        tmp_path, client, source_id="cached", title="Species record",
        url="https://powo.science.kew.org/taxon/1", record_locator="Example planta",
    )
    assert source["accessed_at"] == "2026-11-01"


@pytest.mark.parametrize(
    "url",
    [
        "http://powo.science.kew.org/taxon/1",
        "https://powo.science.kew.org/search?name=example",
        "https://untrusted.example/taxon/1",
        "https://api.gbif.org/v1/species/42",
    ],
)
def test_capture_rejects_non_authoritative_or_discovery_urls(tmp_path, url):
    with pytest.raises(ValueError):
        capture_source(
            tmp_path, Client(), source_id="record", title="Record", url=url,
            record_locator="Example planta",
        )


def test_capture_reports_network_error_and_redirect_without_success_fallback(tmp_path):
    with pytest.raises(RuntimeError, match="dns_error"):
        capture_source(
            tmp_path, Client(status=None), source_id="record", title="Record",
            url="https://powo.science.kew.org/taxon/1", record_locator="Example planta",
        )
    with pytest.raises(ValueError, match="redirected"):
        capture_source(
            tmp_path,
            Client(final_url="https://powo.science.kew.org/taxon/2"),
            source_id="record", title="Record",
            url="https://powo.science.kew.org/taxon/1", record_locator="Example planta",
        )
