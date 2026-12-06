"""Network relay: run web retrieval on a GitHub-hosted runner and pull the evidence back.

Direct retrieval can fail in restricted environments even though GitHub is reachable.
The relay stages raw responses as Actions artifacts. Failures are recorded, never
converted into evidence.
"""

from __future__ import annotations

import base64
import hashlib
import json
import re
import shutil
import subprocess
import tempfile
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Sequence
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

EVIDENCE_BRANCH = "main"
EVIDENCE_ROOT = "research_evidence/relay"
WORKFLOW_FILE = "research-relay.yml"
MAX_BODY_BYTES = 20_000_000
USER_AGENT = "errington-gardening-research/1.0 (+https://github.com/smokydastona/gardening)"
JOBS = ("fetch-urls", "gbif-taxonomy", "research-validate")

GhRunner = Callable[[Sequence[str]], str]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class _Recorder(HTTPRedirectHandler):
    def __init__(self) -> None:
        self.chain: list[dict[str, object]] = []

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        self.chain.append({"from": req.full_url, "status": code, "to": newurl})
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_one(url: str, index: int, out_dir: Path, timeout: float, retries: int) -> dict:
    entry: dict[str, object] = {
        "url": url,
        "retrieved_at_utc": _now(),
        "fetch_status": "ERROR",
        "http_status": None,
        "final_url": "",
        "redirects": [],
        "content_type": "",
        "bytes": 0,
        "sha256": "",
        "body_file": "",
        "error": "",
        "attempts": 0,
    }
    if urlsplit(url).scheme not in ("http", "https"):
        entry["error"] = "only http and https URLs are supported"
        return entry
    for attempt in range(1, retries + 1):
        entry["attempts"] = attempt
        recorder = _Recorder()
        opener = build_opener(recorder)
        try:
            with opener.open(
                Request(url, headers={"User-Agent": USER_AGENT}), timeout=timeout
            ) as response:
                body = response.read(MAX_BODY_BYTES + 1)
                entry.update(
                    http_status=response.status,
                    final_url=response.geturl(),
                    content_type=response.headers.get("Content-Type", ""),
                )
        except HTTPError as error:
            body = error.read(MAX_BODY_BYTES + 1) if error.fp else b""
            entry.update(
                http_status=error.code,
                final_url=error.url or url,
                content_type=error.headers.get("Content-Type", "") if error.headers else "",
                error=f"HTTP {error.code}: {error.reason}",
            )
            if error.code in (429, 500, 502, 503, 504) and attempt < retries:
                entry["redirects"] = recorder.chain
                time.sleep(min(30, 2**attempt))
                continue
        except (URLError, TimeoutError, OSError) as error:
            entry["error"] = f"{type(error).__name__}: {error}"
            if attempt < retries:
                time.sleep(min(30, 2**attempt))
                continue
            return entry
        entry["redirects"] = recorder.chain
        if len(body) > MAX_BODY_BYTES:
            entry.update(fetch_status="TOO_LARGE", error="response exceeds size limit")
            return entry
        digest = hashlib.sha256(body).hexdigest()
        name = f"{index:03d}_{digest[:12]}.body"
        (out_dir / name).write_bytes(body)
        ok = entry["http_status"] is not None and 200 <= int(entry["http_status"]) < 300  # type: ignore[arg-type]
        entry.update(
            fetch_status="OK" if ok else "HTTP_ERROR",
            bytes=len(body),
            sha256=digest,
            body_file=name,
        )
        return entry
    return entry


def fetch_urls(urls: Sequence[str], out_dir: Path, timeout: float = 30.0, retries: int = 3) -> dict:
    """Fetch every URL, keeping raw bodies and metadata; individual failures never abort."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results = [fetch_one(url, i, out_dir, timeout, retries) for i, url in enumerate(urls, 1)]
    index = {
        "generated_at_utc": _now(),
        "note": "Retrieval records only; a successful fetch is not verification of content.",
        "results": results,
    }
    (out_dir / "index.json").write_text(json.dumps(index, indent=2) + "\n", encoding="utf-8")
    return index


def parse_urls(text: str) -> list[str]:
    seen: list[str] = []
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#") and line not in seen:
            seen.append(line)
    return seen


def default_gh(args: Sequence[str]) -> str:
    result = subprocess.run(["gh", *args], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args[:3])} failed: {result.stderr.strip()}")
    return result.stdout


def github_repository(repo_dir: Path) -> str:
    url = subprocess.run(
        ["git", "config", "remote.origin.url"], cwd=repo_dir, capture_output=True, text=True
    ).stdout.strip()
    match = re.search(r"github\.com[:/]([^/]+/[^/.]+?)(?:\.git)?$", url)
    if not match:
        raise ValueError("cannot determine GitHub repository; pass --github-repo owner/name")
    return match.group(1)


def dispatch(
    repo: str,
    job: str,
    urls: Sequence[str] = (),
    ref: str = "main",
    request_id: str | None = None,
    gh: GhRunner = default_gh,
) -> str:
    if job not in JOBS:
        raise ValueError(f"unknown relay job {job!r}; expected one of {JOBS}")
    request_id = request_id or f"{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
    _validate_request_id(request_id)
    gh(
        [
            "workflow",
            "run",
            WORKFLOW_FILE,
            "--repo",
            repo,
            "--ref",
            ref,
            "-f",
            f"job={job}",
            "-f",
            f"request_id={request_id}",
            "-f",
            "urls=" + "\n".join(urls),
        ]
    )
    return request_id


def _contents(repo: str, path: str, gh: GhRunner) -> str:
    return gh(["api", f"repos/{repo}/contents/{path}?ref={EVIDENCE_BRANCH}"])


def _validate_request_id(request_id: str) -> None:
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,99}", request_id, flags=re.ASCII):
        raise ValueError("invalid relay request ID")


def _artifact_run(repo: str, request_id: str, gh: GhRunner) -> int | None:
    _validate_request_id(request_id)
    name = f"research-relay-{request_id}"
    pages = json.loads(
        gh(
            [
                "api",
                "--paginate",
                "--slurp",
                f"repos/{repo}/actions/artifacts?name={name}&per_page=100",
            ]
        )
    )
    matches = [item for page in pages for item in page["artifacts"] if item["name"] == name]
    if len(matches) > 1:
        raise ValueError(f"multiple relay artifacts named {name}; use a unique request ID")
    if not matches:
        return None
    if matches[0]["expired"]:
        raise ValueError(f"relay artifact {name} has expired")
    return int(matches[0]["workflow_run"]["id"])


def wait_for_index(
    repo: str,
    request_id: str,
    timeout: float = 1200,
    poll: float = 15,
    gh: GhRunner = default_gh,
    sleep: Callable[[float], None] = time.sleep,
) -> bool:
    deadline = time.monotonic() + timeout
    while True:
        if _artifact_run(repo, request_id, gh) is not None:
            return True
        if time.monotonic() >= deadline:
            return False
        sleep(poll)


def pull(
    repo: str, request_id: str, out_dir: Path, gh: GhRunner = default_gh, *, legacy: bool = False
) -> list[Path]:
    """Download a staged artifact or explicitly requested historical relay records."""
    _validate_request_id(request_id)
    if not legacy:
        run_id = _artifact_run(repo, request_id, gh)
        if run_id is None:
            raise ValueError(f"no staged artifact found for relay request {request_id}")
        if out_dir.exists():
            raise ValueError(f"relay output already exists: {out_dir}")
        out_dir.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=out_dir.parent) as temp:
            gh(
                [
                    "run",
                    "download",
                    str(run_id),
                    "--repo",
                    repo,
                    "--name",
                    f"research-relay-{request_id}",
                    "--dir",
                    temp,
                ]
            )
            source = Path(temp) / request_id
            index = json.loads((source / "index.json").read_text(encoding="utf-8"))
            if not isinstance(index, dict) or not (
                isinstance(index.get("results"), list)
                or (isinstance(index.get("job"), str) and isinstance(index.get("exit_code"), int))
                or (
                    index.get("job") == "hardiness-sample"
                    and isinstance(index.get("samples"), list)
                )
            ):
                raise ValueError("invalid relay index")
            for entry in index.get("results", []):
                if not isinstance(entry, dict) or not isinstance(entry.get("fetch_status"), str):
                    raise ValueError("invalid relay result")
                name = entry.get("body_file")
                if entry["fetch_status"] == "OK" and not name:
                    raise ValueError("successful relay result has no body")
                if name:
                    if (
                        not isinstance(name, str)
                        or not re.fullmatch(r"[A-Za-z0-9_.-]+", name)
                        or name in {".", ".."}
                    ):
                        raise ValueError(f"invalid relay body filename: {name}")
                    if hashlib.sha256((source / name).read_bytes()).hexdigest() != entry.get(
                        "sha256"
                    ):
                        raise ValueError(f"relay body hash mismatch: {name}")
            shutil.move(str(source), str(out_dir))
        return sorted(path for path in out_dir.iterdir() if path.is_file())

    listing = json.loads(_contents(repo, f"{EVIDENCE_ROOT}/{request_id}", gh))
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    for item in listing:
        if item.get("type") != "file":
            continue
        name = Path(item["name"]).name
        target = out_dir / name
        target.write_bytes(_binary(repo, request_id, name, gh))
        written.append(target)
    return written


def _binary(repo: str, request_id: str, name: str, gh: GhRunner) -> bytes:
    # The JSON form carries lossless base64; files over 1 MB fall back to the blob API.
    meta = json.loads(_contents(repo, f"{EVIDENCE_ROOT}/{request_id}/{name}", gh))
    if meta.get("content"):
        return base64.b64decode(meta["content"])
    blob = json.loads(gh(["api", f"repos/{repo}/git/blobs/{meta['sha']}"]))
    return base64.b64decode(blob["content"])
