from __future__ import annotations

import io
import json
from pathlib import Path
from urllib.error import HTTPError

import pytest

from gardening.research.client import ResearchClient, classify_error, safe_url
from gardening.research.exceptions import CircuitOpenError, ResearchRequestError


class FakeResponse:
    headers = {"Content-Type": "application/json", "ETag": '"abc"'}

    def __init__(self, body=b'{"ok": true}'):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return self.body[:size]

    def getcode(self):
        return 200

    def geturl(self):
        return "https://research-client-test.example.test/resource"


def test_safe_url_redacts_credentials_and_sensitive_query_values():
    assert safe_url(
        "https://user:password@example.test/record?api_key=secret&name=fern"
    ) == "https://example.test/record?api_key=%5BREDACTED%5D&name=fern"


def test_research_url_rejects_embedded_credentials(tmp_path: Path):
    client = ResearchClient(tmp_path)
    with pytest.raises(ValueError, match="absolute HTTPS"):
        client.get("https://user:secret@example.test/data", provider="test")


def test_http_error_categories_remain_distinct():
    assert classify_error(403, "denied") == "access_denied"
    assert classify_error(404, "missing") == "not_found"
    assert classify_error(429, "slow down") == "rate_limited"
    assert classify_error(503, "unavailable") == "server_error"


def test_client_honours_retry_after_and_retries_rate_limited_request(tmp_path: Path):
    calls = []
    sleeps = []

    def opener(request, timeout):
        calls.append(timeout)
        if len(calls) == 1:
            raise HTTPError(request.full_url, 429, "slow down",
                            {"Retry-After": "2"}, io.BytesIO())
        return FakeResponse()

    client = ResearchClient(
        tmp_path, retries=1, minimum_interval=0, connect_timeout=3,
        read_timeout=4, opener=opener, sleep=sleeps.append, clock=lambda: 100.0,
    )
    result = client.get("https://research-client-test.example.test/resource", provider="test")

    assert result["status"] == 200
    assert result["attempts"] == 2
    assert calls == [3, 3]
    assert sleeps == [2.0]


@pytest.mark.parametrize("status", [429, 503])
def test_long_provider_cooldown_defers_requests_without_shortening_it(tmp_path, status):
    now = [100.0]
    calls = []
    sleeps = []
    url = f"https://long-cooldown-{status}.example.test/resource"

    def opener(request, timeout):
        calls.append(request.full_url)
        if len(calls) == 1:
            raise HTTPError(request.full_url, status, "retry later",
                            {"Retry-After": "10206"}, io.BytesIO())
        return FakeResponse()

    client = ResearchClient(
        tmp_path, retries=3, minimum_interval=0, circuit_threshold=1,
        opener=opener, sleep=sleeps.append, clock=lambda: now[0],
        wall_clock=lambda: now[0],
    )
    result = client.get(url, provider="test")
    assert result["status"] == status
    assert result["attempts"] == 1
    assert result["retry_after"] == "10206"
    assert sleeps == []
    now[0] += 301
    with pytest.raises(CircuitOpenError):
        client.get(url, provider="test")
    assert len(calls) == 1
    now[0] = 10306.0
    assert client.get(url, provider="test")["status"] == 200


def test_cooldown_survives_client_and_process_state_reset(tmp_path):
    from gardening.research.client import _HOST_STATE

    url = "https://persistent-cooldown.example.test/resource"

    def limited(request, timeout):
        raise HTTPError(request.full_url, 429, "retry later",
                        {"Retry-After": "10206"}, io.BytesIO())

    first = ResearchClient(
        tmp_path, opener=limited, minimum_interval=0, wall_clock=lambda: 1000,
    )
    assert first.get(url, provider="test")["error_class"] == "rate_limited"
    _HOST_STATE.pop("persistent-cooldown.example.test", None)
    calls = []
    second = ResearchClient(
        tmp_path, opener=lambda *a, **k: calls.append(a), wall_clock=lambda: 1301,
    )
    with pytest.raises(CircuitOpenError) as exc:
        second.get(url, provider="test")
    assert exc.value.remaining_seconds == 9905
    assert calls == []


def test_offline_replay_preserves_original_timestamp_without_network(tmp_path):
    url = "https://offline-cache.example.test/resource"
    online = ResearchClient(tmp_path, opener=lambda *a, **k: FakeResponse(), minimum_interval=0)
    original = online.get(url, provider="test")
    calls = []
    offline = ResearchClient(
        tmp_path, cache_ttl_seconds=0, opener=lambda *a, **k: calls.append(a),
    )
    replayed = offline.get(url, provider="test", offline=True)
    assert replayed["cache"] == "offline"
    assert replayed["stale"] is True
    assert replayed["body"] == original["body"]
    assert replayed["retrieved_at_utc"] == original["retrieved_at_utc"]
    with pytest.raises(ResearchRequestError, match="offline_cache_miss"):
        offline.get(url + "/missing", provider="test", offline=True)
    assert calls == []


def test_offline_replay_rejects_corrupt_snapshot(tmp_path):
    url = "https://corrupt-cache.example.test/resource"
    client = ResearchClient(tmp_path, opener=lambda *a, **k: FakeResponse(), minimum_interval=0)
    client.get(url, provider="test")
    path = client._cache_path(url)
    entry = json.loads(path.read_text())
    entry["body_b64"] = "ZmFicmljYXRlZA=="
    path.write_text(json.dumps(entry))
    with pytest.raises(ResearchRequestError, match="cache_integrity_error"):
        client.get(url, provider="test", offline=True)


def test_terminal_server_error_persists_short_retry_after(tmp_path):
    url = "https://short-server-cooldown.example.test/resource"

    def limited(request, timeout):
        raise HTTPError(request.full_url, 503, "retry later",
                        {"Retry-After": "2"}, io.BytesIO())

    client = ResearchClient(
        tmp_path, retries=0, opener=limited, minimum_interval=0, wall_clock=lambda: 1000,
    )
    assert client.get(url, provider="test")["status"] == 503
    restarted = ResearchClient(tmp_path, wall_clock=lambda: 1001)
    with pytest.raises(CircuitOpenError) as error:
        restarted.get(url, provider="test")
    assert error.value.remaining_seconds == 1
