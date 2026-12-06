from __future__ import annotations

import base64
import functools
import hashlib
import http.server
import json
import threading
from pathlib import Path

import pytest

from gardening import cli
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


def test_dispatch_pull_and_wait_use_staged_artifact(tmp_path):
    calls = []
    payload = b"\x00binary"

    def gh(args):
        calls.append(list(args))
        if args[0] == "workflow":
            return ""
        if args[0] == "run":
            target = Path(args[args.index("--dir") + 1]) / "req1"
            target.mkdir()
            (target / "x.body").write_bytes(payload)
            (target / "index.json").write_text(
                json.dumps(
                    {
                        "results": [
                            {
                                "body_file": "x.body",
                                "sha256": hashlib.sha256(payload).hexdigest(),
                                "fetch_status": "OK",
                            }
                        ]
                    }
                )
            )
            return ""
        return json.dumps(
            [
                {
                    "artifacts": [
                        {
                            "name": "research-relay-req1",
                            "expired": False,
                            "workflow_run": {"id": 42},
                        }
                    ]
                }
            ]
        )

    rid = relay.dispatch("o/r", "fetch-urls", ["https://example.org"], request_id="req1", gh=gh)
    assert rid == "req1" and "job=fetch-urls" in calls[0]
    assert relay.wait_for_index("o/r", "req1", timeout=1, gh=gh)
    written = relay.pull("o/r", "req1", tmp_path / "result", gh=gh)
    assert (tmp_path / "result" / "x.body").read_bytes() == payload
    assert len(written) == 2
    assert ["run", "download", "42"] == calls[-1][:3]


def test_wait_times_out_when_no_results():
    def gh(args):
        return '[{"artifacts":[]}]'

    assert not relay.wait_for_index("o/r", "x", timeout=0, poll=0, gh=gh, sleep=lambda _: None)


def test_legacy_relay_requires_explicit_opt_in(tmp_path):
    payload = b"historical"

    def gh(args):
        if args[-1].endswith("/research_evidence/relay/req1?ref=main"):
            return json.dumps([{"type": "file", "name": "x.body"}])
        return json.dumps({"content": base64.b64encode(payload).decode(), "sha": "s"})

    relay.pull("o/r", "req1", tmp_path, gh=gh, legacy=True)
    assert (tmp_path / "x.body").read_bytes() == payload


@pytest.mark.parametrize("request_id", ["../escape", "a/b", "", "-invalid", "a" * 101])
def test_relay_rejects_unsafe_request_ids(request_id, tmp_path):
    with pytest.raises(ValueError, match="request ID"):
        relay.pull("o/r", request_id, tmp_path, gh=lambda _: "")


def test_artifact_errors_are_not_silently_treated_as_pending():
    def gh(_):
        raise RuntimeError("GitHub API unavailable")

    with pytest.raises(RuntimeError, match="unavailable"):
        relay.wait_for_index("o/r", "req1", timeout=0, gh=gh)


@pytest.mark.parametrize("expired,duplicate", [(True, False), (False, True)])
def test_expired_or_ambiguous_artifacts_fail(expired, duplicate):
    item = {"name": "research-relay-req1", "expired": expired, "workflow_run": {"id": 42}}
    with pytest.raises(ValueError):
        relay.wait_for_index(
            "o/r",
            "req1",
            timeout=0,
            gh=lambda _: json.dumps([{"artifacts": [item] * (2 if duplicate else 1)}]),
        )


def test_artifact_body_hash_mismatch_does_not_publish_output(tmp_path):
    def gh(args):
        if args[0] == "run":
            target = Path(args[args.index("--dir") + 1]) / "req1"
            target.mkdir()
            (target / "x.body").write_bytes(b"altered")
            (target / "index.json").write_text(
                json.dumps(
                    {"results": [{"body_file": "x.body", "sha256": "wrong", "fetch_status": "OK"}]}
                )
            )
            return ""
        return json.dumps(
            [
                {
                    "artifacts": [
                        {
                            "name": "research-relay-req1",
                            "expired": False,
                            "workflow_run": {"id": 42},
                        }
                    ]
                }
            ]
        )

    with pytest.raises(ValueError, match="hash mismatch"):
        relay.pull("o/r", "req1", tmp_path / "result", gh=gh)
    assert not (tmp_path / "result").exists()


def test_failed_retrieval_remains_staged_and_returns_failure(tmp_path, monkeypatch):
    def pull(_repo, _request, out_dir, **_kwargs):
        out_dir.mkdir()
        (out_dir / "index.json").write_text(
            json.dumps({"results": [{"fetch_status": "HTTP_ERROR"}]})
        )
        return [out_dir / "index.json"]

    monkeypatch.setattr(relay, "pull", pull)
    assert cli._relay_pull_id("o/r", "req1", tmp_path) == 1
    assert (tmp_path / "req1" / "index.json").is_file()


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


def test_openplantdb_ambiguous_species_does_not_select_arbitrary_cultivar():
    from gardening.research import openplantdb

    registry = [
        {
            "plant_id": "p1",
            "display_name": "Bean",
            "latin_name": "Phaseolus vulgaris",
            "category": "vegetable",
        }
    ]
    plants = [
        {"slug": "one", "scientific_name": "Phaseolus vulgaris", "sun": "full"},
        {"slug": "two", "scientific_name": "Phaseolus vulgaris", "sun": "shade"},
    ]
    for candidates in (plants, list(reversed(plants))):
        row = openplantdb.crossref(registry, candidates, "commit", "sha256")[0]
        assert row["match_level"] == "species" and row["matched_records"] == 2
        assert row["species_level_slug"] == row["sun"] == ""
        assert row["source_dataset_sha256"] == "sha256"
        assert row["status"] == "secondary-lead-unverified"


def test_openplantdb_does_not_treat_missing_or_group_names_as_species():
    from gardening.research import openplantdb

    registry = [
        {"plant_id": "p1", "display_name": "Unknown", "latin_name": "", "category": "flower"},
        {
            "plant_id": "p2",
            "display_name": "Group",
            "latin_name": "Rosa spp.",
            "category": "flower",
        },
        {
            "plant_id": "p3",
            "display_name": "Hybrid",
            "latin_name": "Rosa × alba",
            "category": "flower",
        },
    ]
    plants = [
        {"slug": "unknown", "scientific_name": ""},
        {"slug": "group", "scientific_name": "Rosa spp."},
        {"slug": "rose", "scientific_name": "Rosa alba"},
    ]
    rows = openplantdb.crossref(registry, plants, "commit")
    assert [row["match_level"] for row in rows] == ["none", "genus-only", "genus-only"]
    assert all(not row["species_level_slug"] for row in rows)


def test_openplantdb_rejects_mismatched_dataset_blob(tmp_path, monkeypatch):
    from gardening.research import openplantdb

    (tmp_path / "plants.json").write_text("[]")
    monkeypatch.chdir(tmp_path)
    with pytest.raises(SystemExit):
        openplantdb.main([str(tmp_path), "a" * 40, "--expected-blob-sha", "b" * 40])
    assert not (tmp_path / "reports" / "OPENPLANTDB_CROSSREF.csv").exists()


def test_openplantdb_cli_generates_hash_bound_candidate_report(tmp_path, monkeypatch):
    import csv

    from gardening.research import openplantdb

    data = json.dumps([
        {"slug": "one", "scientific_name": "Phaseolus vulgaris", "category": "vegetable"},
        {"slug": "two", "scientific_name": "Phaseolus vulgaris", "category": "vegetable"},
    ]).encode()
    (tmp_path / "plants.json").write_bytes(data)
    (tmp_path / "plant_registry.csv").write_text(
        "plant_id,display_name,latin_name,category\n"
        "p1,Bean,Phaseolus vulgaris,vegetable\n"
    )
    blob = hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()
    monkeypatch.chdir(tmp_path)
    assert openplantdb.main([str(tmp_path), "a" * 40, "--expected-blob-sha", blob]) == 0
    with (tmp_path / "reports" / "OPENPLANTDB_CROSSREF.csv").open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 1
    assert rows[0]["matched_records"] == "2" and rows[0]["species_level_slug"] == ""
    assert rows[0]["source_commit"] == "a" * 40
    assert rows[0]["source_dataset_sha256"] == hashlib.sha256(data).hexdigest()
    assert rows[0]["status"] == "secondary-lead-unverified"
