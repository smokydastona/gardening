from __future__ import annotations

import base64
import functools
import http.server
import json
import threading

from gardening.research import relay


def _serve(directory):
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(directory))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def test_fetch_urls_records_success_and_failures_without_aborting(tmp_path):
    (tmp_path / "site").mkdir()
    (tmp_path / "site" / "a.txt").write_text("hello")
    server = _serve(tmp_path / "site")
    base = f"http://127.0.0.1:{server.server_port}"
    try:
        index = relay.fetch_urls(
            [
                f"{base}/a.txt",
                f"{base}/missing",
                "http://nonexistent.invalid/",
                "file:///etc/passwd",
            ],
            tmp_path / "out",
            timeout=3,
            retries=1,
        )
    finally:
        server.shutdown()
    ok, missing, dns, scheme = index["results"]
    assert (
        ok["fetch_status"] == "OK" and (tmp_path / "out" / ok["body_file"]).read_bytes() == b"hello"
    )
    assert len(ok["sha256"]) == 64
    assert missing["fetch_status"] == "HTTP_ERROR" and missing["http_status"] == 404
    assert dns["fetch_status"] == "ERROR" and dns["error"]
    assert scheme["error"].startswith("only http")
    assert json.loads((tmp_path / "out" / "index.json").read_text())["results"][0]["url"].endswith(
        "a.txt"
    )


def test_dispatch_pull_and_wait_use_gh_api(tmp_path):
    calls = []
    payload = b"\x00binary"

    def gh(args):
        calls.append(list(args))
        if args[0] == "workflow":
            return ""
        path = args[1]
        if path.endswith("/research_evidence/relay/req1?ref=main"):
            return json.dumps([{"type": "file", "name": "x.body"}])
        return json.dumps({"content": base64.b64encode(payload).decode(), "sha": "s"})

    rid = relay.dispatch("o/r", "fetch-urls", ["https://example.org"], request_id="req1", gh=gh)
    assert rid == "req1" and "job=fetch-urls" in calls[0]
    assert relay.wait_for_index("o/r", "req1", timeout=1, gh=gh)
    written = relay.pull("o/r", "req1", tmp_path, gh=gh)
    assert written[0].read_bytes() == payload


def test_wait_times_out_when_no_results(tmp_path):
    def gh(args):
        raise RuntimeError("404")

    assert not relay.wait_for_index("o/r", "x", timeout=0, poll=0, gh=gh, sleep=lambda _: None)


def test_openplantdb_crossref_matches_species_and_marks_leads_unverified():
    from gardening.research import openplantdb

    registry = [
        {
            "plant_id": "p1",
            "display_name": "Kale",
            "latin_name": "Brassica oleracea var. sabellica",
            "category": "vegetable",
        },
        {
            "plant_id": "p2",
            "display_name": "X",
            "latin_name": "Nonexistus herba",
            "category": "herb",
        },
    ]
    plants = [
        {
            "slug": "kale",
            "scientific_name": "Brassica oleracea",
            "category": "vegetable",
            "usda_zones": {"min": 2, "max": 9},
            "sun": "full",
            "water": "moderate",
            "height_in": {"min": 12, "max": 24},
        }
    ]
    rows = openplantdb.crossref(registry, plants, "abc")
    assert (
        rows[0]["match_level"] == "species"
        and rows[0]["usda_zones"] == "2-9"
        and rows[0]["category_agrees"]
    )
    assert rows[1]["match_level"] == "none" and {r["status"] for r in rows} == {
        "secondary-lead-unverified"
    }
