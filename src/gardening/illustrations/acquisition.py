"""Rights-aware acquisition of reference photographs from Wikimedia Commons.

Downloads are stored unmodified, hashed, de-duplicated and placed in a review queue. Nothing
acquired here is ever marked as a verified botanical reference: identification and licence
must be confirmed by a person, who then copies the record into the plant's evidence file.
Only public-domain/CC0 licences are recorded as AI-input permitted automatically; every other
licence stays "unverified" (attribution, share-alike or AI-processing terms need a human
decision) and NC/ND licences are recorded as not permitted.
"""

from __future__ import annotations

import hashlib
import html
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from PIL import Image

from gardening.illustrations.publication_gate import keyify

ALLOWED_HOSTS = {"commons.wikimedia.org", "upload.wikimedia.org"}
API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "ErringtonGardening/0.1 (https://github.com/smokydastona/gardening)"
MAX_BYTES = 60 * 1024 * 1024
QUEUE = "plant_illustrations/manifests/reference_review_queue.json"
REFERENCES = "plant_illustrations/references"

Fetcher = Callable[[str], bytes]


def classify_licence(short_name: str) -> dict[str, str]:
    name = (short_name or "").strip().lower()
    if re.search(
        r"\b(nc|nd)\b|non-?commercial|no-?derivs", name.replace("-", " ")
    ) and name.startswith("cc"):
        return {"class": "restricted", "ai_input": "not-permitted"}
    if name in ("cc0", "cc0 1.0", "public domain", "pd", "pdm") or name.startswith(
        ("pd-", "pd ", "public domain", "cc0")
    ):
        return {"class": "public-domain", "ai_input": "permitted"}
    if name.startswith("cc by-sa") or name.startswith("cc-by-sa"):
        return {"class": "cc-by-sa", "ai_input": "unverified"}
    if name.startswith("cc by") or name.startswith("cc-by"):
        return {"class": "cc-by", "ai_input": "unverified"}
    return {"class": "unknown", "ai_input": "unverified"}


AI_INPUT_STATUS = {"permitted": "AI_INPUT_PERMITTED", "not-permitted": "AI_INPUT_PROHIBITED"}


def ai_input_status(basis: str) -> str:
    """Three-state rights outcome; anything unresolved stays pending a person's review."""
    return AI_INPUT_STATUS.get(basis, "AI_INPUT_PENDING_REVIEW")


def _strip(value: object) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", str(value or ""))).strip()


def _check_url(url: str) -> None:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname not in ALLOWED_HOSTS:
        raise ValueError(
            f"refusing to fetch {url!r}: only https Wikimedia Commons hosts are allowed"
        )


def http_fetch(
    url: str, *, attempts: int = 4, sleep: Callable[[float], None] = time.sleep
) -> bytes:
    """Fetch with a descriptive User-Agent, exponential backoff and honouring Retry-After."""
    _check_url(url)
    for attempt in range(1, attempts + 1):
        try:
            request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(request, timeout=60) as response:
                data = response.read(MAX_BYTES + 1)
            if len(data) > MAX_BYTES:
                raise ValueError(f"{url} exceeds the {MAX_BYTES}-byte limit")
            return data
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


def cached_fetch(cache: Path, fetch: Fetcher = http_fetch) -> Fetcher:
    """Never download the same URL twice."""

    def fetcher(url: str) -> bytes:
        path = cache / hashlib.sha256(url.encode()).hexdigest()
        if path.is_file():
            return path.read_bytes()
        data = fetch(url)
        cache.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        return data

    return fetcher


def parse_imageinfo(payload: dict) -> list[dict]:
    """Normalise a Commons ``prop=imageinfo&iiprop=url|extmetadata|size|sha1`` response."""
    records = []
    for page in (payload.get("query", {}).get("pages") or {}).values():
        info = (page.get("imageinfo") or [None])[0]
        if not info or not info.get("url"):
            continue
        meta = info.get("extmetadata") or {}
        value = lambda key: _strip((meta.get(key) or {}).get("value"))  # noqa: E731
        licence = value("LicenseShortName")
        records.append(
            {
                "title": page.get("title", ""),
                "source_url": info.get("descriptionurl", ""),
                "download_url": info["url"],
                "creator": value("Artist"),
                "credit": value("Credit"),
                "date": value("DateTimeOriginal"),
                "description": value("ImageDescription"),
                "license": licence,
                "license_url": value("LicenseUrl"),
                "usage_terms": value("UsageTerms"),
                "restrictions": value("Restrictions"),
                "width": info.get("width"),
                "height": info.get("height"),
                "commons_sha1": info.get("sha1"),
                **{f"licence_{k}": v for k, v in classify_licence(licence).items()},
            }
        )
    return records


def search_commons(query: str, fetch: Fetcher, limit: int = 10) -> list[dict]:
    params = {
        "action": "query",
        "generator": "search",
        "gsrsearch": f"filetype:bitmap {query}",
        "gsrnamespace": "6",
        "gsrlimit": str(max(1, min(limit, 50))),
        "prop": "imageinfo",
        "iiprop": "url|extmetadata|size|sha1",
        "format": "json",
    }
    return parse_imageinfo(json.loads(fetch(f"{API}?{urllib.parse.urlencode(params)}")))


def _queue_path(repo: Path) -> Path:
    return repo / QUEUE


def load_queue(repo: Path) -> list[dict]:
    path = _queue_path(repo)
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else []


def acquire(
    repo: Path, plant_name: str, record: dict, fetch: Fetcher, *, view: str = "unclassified"
) -> dict:
    """Download one candidate reference unmodified and queue it for human review."""
    queue = load_queue(repo)
    key = keyify(plant_name)
    if any(
        item["download_url"] == record["download_url"] and item["plant_key"] == key
        for item in queue
    ):
        return {"status": "already-queued", "url": record["download_url"]}
    data = fetch(record["download_url"])
    digest = hashlib.sha256(data).hexdigest()
    if any(item["sha256"] == digest for item in queue):
        return {"status": "duplicate-bytes", "sha256": digest}
    with Image.open(io.BytesIO(data)) as image:
        image.verify()
    with Image.open(io.BytesIO(data)) as image:
        width, height = image.size
    original = Path(urllib.parse.unquote(urllib.parse.urlparse(record["download_url"]).path)).name
    local = f"{digest[:12]}-{re.sub(r'[^A-Za-z0-9._-]+', '_', original)}"
    target = repo / REFERENCES / key / local
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(data)
    entry = {
        "plant_key": key,
        "path": target.relative_to(repo).as_posix(),
        "original_filename": original,
        "local_filename": local,
        "source_url": record["source_url"],
        "download_url": record["download_url"],
        "creator": record["creator"],
        "license": record["license"],
        "license_url": record.get("license_url", ""),
        "licence_class": record["licence_class"],
        "ai_input_permitted": record["licence_ai_input"] == "permitted",
        "ai_input_basis": record["licence_ai_input"],
        "ai_input_status": ai_input_status(record["licence_ai_input"]),
        "view_guess": view,
        "width": width,
        "height": height,
        "sha256": digest,
        "downloaded_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "review_status": "needs-identification-and-licence-review",
        "verified_reference": False,
    }
    queue.append(entry)
    path = _queue_path(repo)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(queue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"status": "queued", **entry}
