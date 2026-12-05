from __future__ import annotations

import io
from pathlib import Path
from urllib.error import HTTPError

import pytest

from gardening.research.client import ResearchClient, classify_error, safe_url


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
