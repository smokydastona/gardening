import datetime
import io
import socket
import subprocess
import sys
import threading
import urllib.error
from email.message import Message
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch

import yaml

import check_research_links as links
import inspect_research_sources as sources


def test_candidate_urls_deduplicates_library_and_includes_blocked_sources():
    urls = links.candidate_urls(
        "| Source | https://example.org/page | use |\n[Source](https://example.org/page)\n"
    )
    assert urls.count("https://example.org/page") == 1
    assert set(links.ADDITIONAL_URLS).issubset(urls)


def test_success_records_redirect_and_content_type():
    headers = Message()
    headers["Content-Type"] = "application/json; charset=utf-8"

    class Response(io.BytesIO):
        status = 200

        def geturl(self):
            return "https://example.org/final"

    response = Response(b"{}")
    response.headers = headers
    with patch.object(links.urllib.request, "urlopen", return_value=response):
        result = links.check_url("https://example.org/start")
    assert result == {
        "url": "https://example.org/start",
        "status": "reachable",
        "http_status": 200,
        "final_url": "https://example.org/final",
        "content_type": "application/json",
    }


def test_dns_and_http_errors_are_distinct():
    with patch.object(
        links.urllib.request,
        "urlopen",
        side_effect=urllib.error.URLError(socket.gaierror("name resolution failed")),
    ):
        assert links.check_url("https://example.org")["status"] == "dns-error"
    with patch.object(
        links.urllib.request,
        "urlopen",
        side_effect=urllib.error.HTTPError("https://example.org/final", 403, "Forbidden", {}, None),
    ):
        result = links.check_url("https://example.org")
    assert result["status"] == "http-error"
    assert result["http_status"] == 403
    assert result["final_url"] == "https://example.org/final"


def test_link_cache_reuses_only_fresh_success_and_preserves_check_time(tmp_path, monkeypatch):
    url = "https://example.org/page"
    success = {
        "url": url, "status": "reachable", "http_status": 200,
        "final_url": url, "content_type": "text/html",
    }
    calls = []
    monkeypatch.setattr(links, "check_url", lambda value: calls.append(value) or success.copy())

    original = links.check_host([url], tmp_path, 60, sleep=lambda _: None)[0]
    cached = links.check_host([url], tmp_path, 60, sleep=lambda _: None)[0]
    assert calls == [url]
    assert cached["cache"] == "fresh"
    assert cached["checked_at_utc"] == original["checked_at_utc"]

    stale = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)
    entry_path = links._cache_path(tmp_path, url)
    entry_path.write_text(entry_path.read_text().replace(original["checked_at_utc"], stale.isoformat()))
    links.check_host([url], tmp_path, 60, sleep=lambda _: None)
    assert calls == [url, url]


def test_failed_refresh_removes_previous_success_and_remains_failure(tmp_path, monkeypatch):
    url = "https://example.org/page"
    monkeypatch.setattr(links, "check_url", lambda value: {
        "url": value, "status": "reachable", "http_status": 200,
        "final_url": value, "content_type": "text/html",
    })
    links.check_host([url], tmp_path, 60, sleep=lambda _: None)
    monkeypatch.setattr(links, "check_url", lambda value: {
        "url": value, "status": "http-error", "http_status": 403,
    })
    result = links.check_host([url], tmp_path, 60, refresh=True, sleep=lambda _: None)[0]
    assert result["status"] == "http-error"
    assert result["attempts"] == 1
    assert not links._cache_path(tmp_path, url).exists()


def test_transient_retry_and_rate_limit_defers_other_urls(tmp_path, monkeypatch):
    urls = ["https://example.org/one", "https://example.org/two"]
    responses = iter([
        {"url": urls[0], "status": "network-error"},
        {"url": urls[0], "status": "http-error", "http_status": 429, "retry_after": "120"},
    ])
    calls = []
    monkeypatch.setattr(links, "check_url", lambda url: calls.append(url) or next(responses))
    waits = []
    result = links.check_host(urls, tmp_path, 60, sleep=waits.append)
    assert calls == [urls[0], urls[0]]
    assert result[0]["attempts"] == 2
    assert result[0]["retry_after_seconds"] == 120
    assert result[1]["status"] == "deferred-host"
    assert not links._cache_path(tmp_path, urls[0]).exists()
    resumed = links.check_host(urls, tmp_path, 60, sleep=lambda _: None)
    assert [row["status"] for row in resumed] == ["deferred-host", "deferred-host"]
    assert waits == [1, 0.5]


def test_cache_rejects_malformed_or_non_success_records(tmp_path):
    url = "https://example.org/page"
    path = links._cache_path(tmp_path, url)
    path.write_text('{"url":"https://example.org/page","status":"reachable","http_status":403}')
    assert links._cached_success(
        tmp_path, url, datetime.datetime.now(datetime.timezone.utc), 60
    ) is None


def test_real_local_http_retry_and_cache(tmp_path):
    class Handler(BaseHTTPRequestHandler):
        requests = 0

        def do_GET(self):
            Handler.requests += 1
            self.send_response(503 if Handler.requests == 1 else 200)
            self.send_header("Content-Type", "text/plain")
            self.end_headers()
            self.wfile.write(b"ok")

        def log_message(self, format, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/source"
        result = links.check_host([url], tmp_path, 60, sleep=lambda _: None)[0]
        assert result["status"] == "reachable"
        assert result["attempts"] == 2
        assert links.check_host([url], tmp_path, 60, sleep=lambda _: None)[0]["cache"] == "fresh"
        assert Handler.requests == 2
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


def test_source_metadata_extracts_headings_and_taxon_match():
    assert sources.describe_content("html", b"<title>Climate</title><h1>Nanaimo</h1>") == {
        "title": "Climate",
        "h1": "Nanaimo",
    }
    result = sources.describe_content(
        "json", b'{"scientificName":"Eruca vesicaria","matchType":"EXACT"}'
    )
    assert result["scientificName"] == "Eruca vesicaria"
    assert result["matchType"] == "EXACT"


def test_source_inspection_reports_fetch_errors():
    with patch.object(
        sources.urllib.request, "urlopen", side_effect=urllib.error.URLError("offline")
    ):
        result = sources.inspect("https://example.org", "html")
    assert result["status"] == "error"
    assert "offline" in result["error"]


def test_research_link_workflow_runs_without_cli_dependencies():
    root = Path(__file__).resolve().parents[2]
    workflow = yaml.safe_load(
        (root / ".github/workflows/build-encyclopedia.yml").read_text(encoding="utf-8")
    )
    steps = workflow["jobs"]["research-links"]["steps"]
    link_step = next(step for step in steps if step.get("name") == "Check candidate research links")
    assert link_step["run"] == "python check_research_links.py"
    save_step = next(step for step in steps if step.get("name") == "Save successful link checks")
    assert "always()" in save_step["if"]
    subprocess.run(
        [sys.executable, "-S", "-c", "import check_research_links"],
        cwd=root,
        check=True,
    )
