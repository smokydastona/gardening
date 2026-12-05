from __future__ import annotations

import hashlib
import json

import pytest

from gardening.research.assessment import GBIF_BACKBONE, assess_gbif_taxon


class Client:
    def __init__(self, record, **overrides):
        body = json.dumps(record).encode()
        self.response = {
            "status": 200,
            "request_url": "https://api.gbif.org/v1/species/42",
            "final_url": "https://api.gbif.org/v1/species/42",
            "body": body,
            "response_sha256": hashlib.sha256(body).hexdigest(),
            "content_type": "application/json; charset=utf-8",
            "retrieved_at_utc": "2024-01-01T00:00:00+00:00",
            "cache": "refreshed",
            **overrides,
        }

    def get(self, url, *, provider):
        assert url == "https://api.gbif.org/v1/species/42"
        assert provider == "GBIF"
        return self.response


@pytest.fixture
def record():
    return {
        "key": 42, "datasetKey": GBIF_BACKBONE, "kingdom": "Plantae",
        "canonicalName": "Example planta", "scientificName": "Example planta L.",
        "authorship": "L.", "rank": "SPECIES", "family": "Exampleaceae",
        "taxonomicStatus": "ACCEPTED",
    }


def test_exact_gbif_record_is_only_one_taxonomic_source(record):
    result = assess_gbif_taxon(Client(record), 42, "Example planta")
    assert result["record_supports_exact_accepted_name"]
    assert result["record"]["authorship"] == "L."
    assert hashlib.sha256(result["response_text"].encode()).hexdigest() == result["response_sha256"]
    assert "not establish independent corroboration" in result["limitations"][0]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("key", 43), ("datasetKey", "other"), ("kingdom", "Animalia"),
        ("canonicalName", "Example other"), ("rank", "GENUS"),
        ("taxonomicStatus", "SYNONYM"), ("authorship", ""),
    ],
)
def test_different_or_incomplete_taxon_concepts_are_not_accepted(record, field, value):
    record[field] = value
    result = assess_gbif_taxon(Client(record), 42, "Example planta")
    assert not result["record_supports_exact_accepted_name"]
    assert result["problems"]


@pytest.mark.parametrize(
    "overrides",
    [
        {"final_url": "https://elsewhere.test/record"},
        {"status": 403},
        {"response_sha256": "0" * 64},
        {"content_type": "text/html"},
        {"retrieved_at_utc": "not-a-date"},
        {"body": b"not-json"},
    ],
)
def test_integrity_or_retrieval_failures_are_not_accepted(record, overrides):
    result = assess_gbif_taxon(Client(record, **overrides), 42, "Example planta")
    assert not result["record_supports_exact_accepted_name"]
    assert result["problems"]


def test_network_failure_reports_category_without_inventing_record_errors(record):
    client = Client(record, status=None, error_class="dns_error")
    result = assess_gbif_taxon(client, 42, "Example planta")
    assert result["error_class"] == "dns_error"
    assert result["problems"] == ["record retrieval did not succeed"]
    assert not result["record_supports_exact_accepted_name"]


def test_invalid_key_or_missing_name_is_rejected(record):
    with pytest.raises(ValueError):
        assess_gbif_taxon(Client(record), True, "Example planta")
    with pytest.raises(ValueError):
        assess_gbif_taxon(Client(record), 42, "")
