import hashlib
import json
import urllib.error

import capture_research_sources as capture


class Response:
    status = 200

    def __init__(self, body):
        self.body = body
        self.headers = self

    def __enter__(self):
        return self

    def __exit__(self, *args):
        pass

    def read(self, size):
        return self.body[:size]

    def get_content_type(self):
        return "text/html"

    def geturl(self):
        return "https://example.test/final"


def test_capture_records_hash_and_errors_without_discarding_successes(tmp_path, monkeypatch):
    monkeypatch.setattr(capture, "OUTPUT", tmp_path)
    monkeypatch.setattr(
        capture, "SOURCES", {"good": "https://example.test/good", "bad": "https://example.test/bad"}
    )

    def fetch(request, timeout):
        if request.full_url.endswith("/bad"):
            raise urllib.error.URLError("unavailable")
        return Response(b"<p>source</p>")

    monkeypatch.setattr(capture.urllib.request, "urlopen", fetch)
    assert capture.main() == 1
    results = json.loads((tmp_path / "manifest.json").read_text())["results"]
    assert results[0]["sha256"] == hashlib.sha256(b"<p>source</p>").hexdigest()
    assert (tmp_path / results[0]["snapshot"]).read_bytes() == b"<p>source</p>"
    assert results[1]["status"] == "error"
    assert "unavailable" in results[1]["error"]


def test_capture_rejects_oversized_source(tmp_path, monkeypatch):
    monkeypatch.setattr(capture, "OUTPUT", tmp_path)
    monkeypatch.setattr(capture, "SOURCES", {"large": "https://example.test/large"})
    monkeypatch.setattr(capture, "MAX_BYTES", 3)
    monkeypatch.setattr(
        capture.urllib.request, "urlopen", lambda *args, **kwargs: Response(b"1234")
    )

    assert capture.main() == 1
    result = json.loads((tmp_path / "manifest.json").read_text())["results"][0]
    assert result["status"] == "error"
    assert "exceeds" in result["error"]
    assert not (tmp_path / "large.html").exists()
