"""Capture exact institutional source records for hash-bound evidence assessment."""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from gardening.research.assessment import AUTHORITY_HOSTS
from gardening.research.client import ResearchClient

SEARCH_KEYS = {"q", "query", "search", "name", "srchkey"}
SOURCE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")


def capture_source(
    repo: Path,
    client: ResearchClient,
    *,
    source_id: str,
    title: str,
    url: str,
    record_locator: str,
    offline: bool = False,
) -> dict:
    """Fetch and hash a supported institutional page; return unapproved source metadata."""
    if not SOURCE_ID.fullmatch(source_id):
        raise ValueError("source_id must be a short ASCII identifier")
    if not isinstance(title, str) or not title.strip():
        raise ValueError("a publication or record title is required")
    if not isinstance(record_locator, str) or not record_locator.strip():
        raise ValueError("a visible record locator is required")
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower()
    authority = AUTHORITY_HOSTS.get(host)
    if (
        parsed.scheme != "https"
        or parsed.username
        or parsed.password
        or authority is None
        or host in {"api.gbif.org", "www.itis.gov"}
        or any(key.casefold() in SEARCH_KEYS for key, _ in parse_qsl(parsed.query))
    ):
        raise ValueError("URL must be an exact HTTPS record on a supported institutional host")

    options = {"offline": True} if offline else {}
    response = client.get(
        url, provider=authority[0], accept="text/html,application/json", **options
    )
    if response.get("status") != 200:
        raise RuntimeError(
            f"source retrieval failed ({response.get('error_class') or response.get('status')})"
        )
    if response.get("final_url") != url:
        raise ValueError("source redirected; verify and capture the final exact record URL")
    body = response.get("body")
    if not isinstance(body, bytes) or not body:
        raise ValueError("source response body is empty")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("source response is not UTF-8 text") from error
    if record_locator not in text:
        raise ValueError("record locator does not occur in the captured source")
    retrieved_at = response.get("retrieved_at_utc")
    if not isinstance(retrieved_at, str):
        raise ValueError("source retrieval timestamp is missing")
    retrieved = datetime.fromisoformat(retrieved_at)
    if retrieved.tzinfo is None or retrieved > datetime.now(timezone.utc):
        raise ValueError("source retrieval timestamp is invalid")
    accessed = retrieved.astimezone(timezone.utc).date().isoformat()
    digest = hashlib.sha256(body).hexdigest()
    relative = Path("build") / "research" / "source-captures" / "snapshots" / f"{source_id}-{digest}.txt"
    snapshot = Path(repo) / relative
    snapshot.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="wb", dir=snapshot.parent, prefix=f".{snapshot.name}.", delete=False
        ) as stream:
            temporary = Path(stream.name)
            stream.write(body)
        temporary.replace(snapshot)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return {
        "source_id": source_id,
        "title": title.strip(),
        "publisher": authority[0],
        "url": url,
        "snapshot_path": relative.as_posix(),
        "sha256": digest,
        "accessed_at": accessed,
        "publication_id": url,
        "retrieval_method": "official_institution_record",
        "http_status": 200,
        "final_url": response["final_url"],
        "content_type": response.get("content_type", ""),
        "adapter": "quoted_evidence_v1",
        "record_locator": record_locator,
        "retrieved_at_utc": response.get("retrieved_at_utc", ""),
        "response_sha256": response.get("response_sha256", ""),
        "capture_method": response.get("capture_method", "http"),
        "browser_version": response.get("browser_version", ""),
        "cache_status": response.get("cache", "miss"),
        "offline_replay": offline,
        "stale_snapshot": response.get("stale", False),
        "review_status": "automated_source_capture_unassessed_claims",
    }


def write_source_record(path: Path, source: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(source, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
