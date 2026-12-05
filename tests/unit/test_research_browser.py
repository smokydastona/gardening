from __future__ import annotations

import io
from urllib.error import HTTPError

import pytest

from gardening.research.browser import BrowserResearchClient
from gardening.research.capture import capture_source
from gardening.research.client import ResearchClient
from gardening.research.exceptions import CircuitOpenError

URL = "https://powo.science.kew.org/taxon/browser-fixture"


def test_browser_capture_has_separate_cache_and_offline_provenance(tmp_path):
    calls = []

    def render(url, locator, timeout):
        calls.append(url)
        assert locator == "Example planta"
        return {
            "status": 200, "final_url": url,
            "body": b"<html><body>Example planta: leaves alternate</body></html>",
            "headers": {
                "Content-Type": "text/html",
            },
            "browser_version": "fixture-version",
        }

    cache = tmp_path / "cache"
    client = BrowserResearchClient(
        cache, record_locator="Example planta", renderer=render, minimum_interval=0,
    )
    captured = capture_source(
        tmp_path, client, source_id="browser", title="Species record",
        url=URL, record_locator="Example planta",
    )
    assert captured["capture_method"] == "browser_dom"
    assert captured["browser_version"] == "fixture-version"
    replay = BrowserResearchClient(
        cache, record_locator="Example planta", renderer=render, cache_ttl_seconds=0,
    )
    offline = capture_source(
        tmp_path, replay, source_id="offline", title="Species record",
        url=URL, record_locator="Example planta", offline=True,
    )
    assert len(calls) == 1
    assert offline["offline_replay"] and offline["stale_snapshot"]
    assert offline["retrieved_at_utc"] == captured["retrieved_at_utc"]
    assert offline["accessed_at"] == captured["accessed_at"]
    assert offline["sha256"] == captured["sha256"]
    assert not ResearchClient(cache)._cache_path(URL).exists()


def test_browser_cannot_bypass_http_provider_cooldown(tmp_path):
    def limited(request, timeout):
        raise HTTPError(request.full_url, 429, "retry later",
                        {"Retry-After": "10206"}, io.BytesIO())

    normal = ResearchClient(tmp_path, opener=limited, minimum_interval=0, wall_clock=lambda: 1000)
    normal.get(URL, provider="Kew POWO")
    calls = []
    browser = BrowserResearchClient(
        tmp_path, record_locator="Example planta",
        renderer=lambda *args: calls.append(args), wall_clock=lambda: 1001,
    )
    with pytest.raises(CircuitOpenError):
        browser.get(URL, provider="Kew POWO")
    assert calls == []


def test_browser_access_denial_does_not_retry_or_return_content(tmp_path):
    calls = []

    def render(url, locator, timeout):
        calls.append(url)
        return {
            "status": 403, "final_url": url,
            "body": b"Access denied", "headers": {},
        }

    client = BrowserResearchClient(
        tmp_path, record_locator="Record", renderer=render, minimum_interval=0,
    )
    result = client.get("https://www.rhs.org.uk/fixture", provider="RHS")
    assert result["error_class"] == "access_denied"
    assert "body" not in result
    assert len(calls) == 1


def test_browser_redirect_is_not_cached_as_the_original_record(tmp_path):
    def render(url, locator, timeout):
        return {
            "status": 200, "final_url": url + "/redirected",
            "body": b"Example planta", "headers": {},
        }

    client = BrowserResearchClient(
        tmp_path, record_locator="Record", renderer=render, minimum_interval=0,
    )
    url = "https://www.efloras.org/fixture"
    with pytest.raises(ValueError, match="redirected"):
        client.get(url, provider="eFloras")
    assert not client._cache_path(url).exists()
