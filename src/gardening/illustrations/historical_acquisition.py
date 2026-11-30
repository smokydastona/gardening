"""Candidate historical-style references from the British Library public-domain book images.

Source: the `biglam/british-library-book-images` dataset (CC0, c. 1510-1900) via its public
search Space. Candidates are stored unmodified under `_unverified/`, hashed, and listed in a
candidate manifest. Nothing here enters the verified library: `promote` requires a named person
who has checked the rights, and the library validator still applies. Historical images are
style/composition references only and are never evidence of a plant's anatomy.
"""

from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from PIL import Image

from gardening.illustrations import reference_library

SPACE = "https://davanstrien-historical-illustration-search.hf.space"
CANDIDATES = "plant_illustrations/manifests/historical_reference_candidates.json"
UNVERIFIED = f"{reference_library.DIRECTORY}/_unverified"
USER_AGENT = "ErringtonGardening/0.1 (https://github.com/smokydastona/gardening)"
MAX_BYTES = 80 * 1024 * 1024
DATASET_URL = "https://huggingface.co/datasets/biglam/british-library-book-images"
RIGHTS = (
    "Public domain (British Library Labs release, CC0 dataset); no known copyright restrictions"
)
Fetcher = Callable[[str], bytes]


def _host_allowed(host: str | None) -> bool:
    return bool(host) and (host == "huggingface.co" or host.endswith((".hf.space", ".hf.co")))


def _check_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not _host_allowed(parsed.hostname):
        raise ValueError(f"refusing to fetch {url!r}: only https Hugging Face hosts are allowed")


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def http_fetch(
    url: str,
    data: bytes | None = None,
    *,
    attempts: int = 4,
    sleep: Callable[[float], None] = time.sleep,
) -> bytes:
    _check_url(url)
    opener = urllib.request.build_opener(_CheckedRedirects)
    for attempt in range(1, attempts + 1):
        try:
            headers = {"User-Agent": USER_AGENT}
            if data is not None:
                headers["Content-Type"] = "application/json"
            with opener.open(
                urllib.request.Request(url, data=data, headers=headers), timeout=90
            ) as response:
                body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise ValueError(f"{url} exceeds the {MAX_BYTES}-byte limit")
            return body
        except urllib.error.HTTPError as error:
            if error.code not in (429, 500, 502, 503, 504) or attempt == attempts:
                raise
            retry_after = error.headers.get("Retry-After", "") if error.headers else ""
            sleep(float(retry_after) if retry_after.isdigit() else min(60.0, 2.0**attempt))
        except urllib.error.URLError:
            if attempt == attempts:
                raise
            sleep(min(60.0, 2.0**attempt))
    raise AssertionError("unreachable")


def _walk(value: object):
    if isinstance(value, dict):
        yield value
        for item in value.values():
            yield from _walk(item)
    elif isinstance(value, list):
        for item in value:
            yield from _walk(item)
    elif isinstance(value, str) and value[:1] in "[{":
        try:
            yield from _walk(json.loads(value))
        except ValueError:
            return


def parse_results(event_stream: str) -> list[dict]:
    """Extract result rows from a Gradio server-sent-event body."""
    payload = None
    event = ""
    for line in event_stream.splitlines():
        if line.startswith("event:"):
            event = line.split(":", 1)[1].strip()
        elif line.startswith("data:") and event == "complete":
            payload = json.loads(line.split(":", 1)[1])
        elif line.startswith("data:") and event == "error":
            raise ValueError(f"search Space reported an error: {line[5:].strip()[:200]}")
    if payload is None:
        raise ValueError("search Space returned no result event")
    rows = [item for item in _walk(payload) if item.get("asset_id") and item.get("full")]
    if not rows:
        raise ValueError(f"no result rows recognised in response: {json.dumps(payload)[:300]}")
    return rows


def search(query: str, *, year_from: int, year_to: int, limit: int, fetch=http_fetch) -> list[dict]:
    body = json.dumps(
        {"data": [query, "all", year_from, year_to, limit, [], [], 0.5, "bl"]}
    ).encode()
    started = json.loads(fetch(f"{SPACE}/gradio_api/call/search_collections", body))
    event_id = urllib.parse.quote(str(started["event_id"]), safe="")
    return parse_results(
        fetch(f"{SPACE}/gradio_api/call/search_collections/{event_id}").decode("utf-8", "replace")
    )


def load_candidates(repo: Path) -> list[dict]:
    path = repo / CANDIDATES
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def _write(repo: Path, records: list[dict]) -> None:
    path = repo / CANDIDATES
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(records, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _book_title(asset_id: str) -> str:
    parts = asset_id.split("_", 4)
    return re.sub(r"\s+", " ", parts[4].rsplit("_", 1)[0]).strip() if len(parts) == 5 else ""


def _absolute(url: str) -> str:
    return url if url.startswith("http") else SPACE + url


def acquire(
    repo: Path, rows: list[dict], query: str, fetch: Fetcher, purpose: str = "engraving-technique"
) -> list[dict]:
    if purpose not in reference_library.PURPOSES:
        raise ValueError(f"purpose must be one of {reference_library.PURPOSES}")
    records = load_candidates(repo)
    outcomes = []
    for row in rows:
        asset_id = str(row["asset_id"])
        if any(item["asset_id"] == asset_id for item in records):
            outcomes.append({"asset_id": asset_id, "status": "already-queued"})
            continue
        url = _absolute(str(row["full"]))
        data = fetch(url)
        digest = hashlib.sha256(data).hexdigest()
        if any(item["sha256"] == digest for item in records):
            outcomes.append({"asset_id": asset_id, "status": "duplicate-bytes"})
            continue
        with Image.open(io.BytesIO(data)) as image:
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            width, height = image.size
            suffix = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}.get(image.format or "", "")
        if not suffix:
            outcomes.append({"asset_id": asset_id, "status": "unsupported-format"})
            continue
        local = f"bl-{re.sub(r'[^A-Za-z0-9]+', '_', asset_id)[:60]}-{digest[:10]}{suffix}"
        target = repo / UNVERIFIED / local
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)
        records.append(
            {
                "id": f"bl-{digest[:12]}",
                "asset_id": asset_id,
                "file": local,
                "source_url": url,
                "collection_url": DATASET_URL,
                "creator": "Unknown (original illustrator or engraver not recorded in the dataset index)",
                "publication": str(
                    row.get("title")
                    or _book_title(asset_id)
                    or "British Library digitised book (title not returned by index)"
                ),
                "approximate_date": str(row.get("year") or "unknown"),
                "copyright_status": RIGHTS,
                "licence": "CC0 1.0 (dataset); public domain",
                "width": width,
                "height": height,
                "sha256": digest,
                "downloaded_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "found_by_query": query,
                "intended_purpose": purpose,
                "purpose": purpose,
                "subject_checked": False,
                "rights_verified_by": "",
                "review_status": "needs-human-rights-and-subject-review",
            }
        )
        outcomes.append({"asset_id": asset_id, "status": "queued", "file": local})
    _write(repo, records)
    return outcomes


def promote(repo: Path, record_id: str, verified_by: str) -> str:
    """Move a reviewed candidate into the verified library. Requires a named human verifier."""
    if not verified_by.strip():
        raise ValueError("a named person must confirm rights and subject before promotion")
    records = load_candidates(repo)
    record = next((item for item in records if item["id"] == record_id), None)
    if record is None:
        raise ValueError(f"unknown candidate {record_id}")
    source = repo / UNVERIFIED / record["file"]
    if not source.is_file():
        raise ValueError(f"candidate file missing: {source}")
    destination = repo / reference_library.DIRECTORY / record["file"]
    shutil.move(source, destination)
    entry = {
        k: v
        for k, v in record.items()
        if k not in {"review_status", "subject_checked", "found_by_query", "collection_url"}
    }
    entry.update(rights_verified_by=verified_by.strip(), ai_input_permitted=True)
    manifest_path = repo / reference_library.MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    manifest["records"].append(entry)
    manifest_path.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    _write(repo, [item for item in records if item["id"] != record_id])
    return destination.relative_to(repo).as_posix()


def verify_artifact(root: Path) -> list[str]:
    """Publish-job guard: only unmodified candidate images plus the candidate manifest may pass."""
    problems = []
    manifest = root / CANDIDATES
    if not manifest.is_file():
        return [f"{CANDIDATES} missing from artifact"]
    allowed = {manifest.resolve()}
    for record in json.loads(manifest.read_text(encoding="utf-8")):
        path = root / UNVERIFIED / str(record.get("file", ""))
        if not path.is_file() or path.is_symlink():
            problems.append(f"{record.get('id')}: image missing or a symlink")
            continue
        allowed.add(path.resolve())
        if hashlib.sha256(path.read_bytes()).hexdigest() != record.get("sha256"):
            problems.append(f"{record.get('id')}: sha256 mismatch")
        if (
            record.get("rights_verified_by")
            or record.get("review_status") != "needs-human-rights-and-subject-review"
        ):
            problems.append(f"{record.get('id')}: artifact may not carry a verification claim")
    for path in root.rglob("*"):
        if path.is_symlink() or (path.is_file() and path.resolve() not in allowed):
            problems.append(f"unexpected artifact content: {path.relative_to(root)}")
    return problems
