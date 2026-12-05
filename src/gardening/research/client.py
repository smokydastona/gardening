"""Rate-limited, cached HTTP retrieval for public botanical research sources."""

from __future__ import annotations

import base64
import hashlib
import json
import random
import socket
import ssl
import tempfile
import time
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from threading import Lock
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit
from urllib.request import Request, urlopen

from gardening.research.exceptions import CircuitOpenError, ResearchRequestError

SENSITIVE_QUERY_KEYS = {"key", "api_key", "apikey", "token", "access_token", "authorization"}
TRANSIENT_STATUSES = {408, 425, 429, 500, 502, 503, 504}
MAX_RETRY_WAIT_SECONDS = 300.0
_HOST_STATE: dict[str, dict[str, Any]] = {}
_HOST_LOCK = Lock()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def safe_url(url: str) -> str:
    parts = urlsplit(url)
    query = [(key, "[REDACTED]" if key.casefold() in SENSITIVE_QUERY_KEYS else value)
             for key, value in parse_qsl(parts.query, keep_blank_values=True)]
    hostname = parts.hostname or ""
    if ":" in hostname and not hostname.startswith("["):
        hostname = f"[{hostname}]"
    try:
        port = f":{parts.port}" if parts.port else ""
    except ValueError:
        port = ""
    return urlunsplit((parts.scheme, hostname + port, parts.path, urlencode(query), ""))


def classify_error(status: int | None, error: BaseException | str) -> str:
    if status == 403:
        return "access_denied"
    if status == 404:
        return "not_found"
    if status == 429:
        return "rate_limited"
    if status is not None and 500 <= status <= 599:
        return "server_error"
    if isinstance(error, ssl.SSLError):
        return "tls_error"
    if isinstance(error, socket.gaierror):
        return "dns_error"
    if isinstance(error, TimeoutError):
        return "timeout"
    if isinstance(error, (URLError, OSError)):
        reason = getattr(error, "reason", None)
        if isinstance(reason, ssl.SSLError):
            return "tls_error"
        if isinstance(reason, socket.gaierror):
            return "dns_error"
        if isinstance(reason, TimeoutError):
            return "timeout"
        return "network_error"
    return "http_error"


def _retry_after(value: str | None, attempt: int, rng: Callable[[], float]) -> float:
    if value:
        try:
            return max(0.0, float(value))
        except ValueError:
            try:
                date = parsedate_to_datetime(value)
                return max(0.0, (date - datetime.now(timezone.utc)).total_seconds())
            except (TypeError, ValueError, OverflowError):
                pass
    return min(60.0, 2.0**attempt + rng())


class ResearchClient:
    """Public GET client with per-host pacing, conditional cache and bounded retries."""

    def __init__(
        self,
        cache_dir: Path,
        *,
        timeout: float = 20.0,
        connect_timeout: float | None = None,
        read_timeout: float | None = None,
        retries: int = 3,
        minimum_interval: float = 1.0,
        cache_ttl_seconds: int = 7 * 86400,
        circuit_threshold: int = 5,
        opener: Callable[..., Any] = urlopen,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
        rng: Callable[[], float] = random.random,
    ) -> None:
        connect_timeout = timeout if connect_timeout is None else connect_timeout
        read_timeout = timeout if read_timeout is None else read_timeout
        if (timeout <= 0 or connect_timeout <= 0 or read_timeout <= 0 or retries < 0
                or minimum_interval < 0 or cache_ttl_seconds < 0):
            raise ValueError("timeout/interval/TTL must be non-negative and retries valid")
        self.cache_dir = Path(cache_dir)
        self.timeout = timeout
        self.connect_timeout = connect_timeout
        self.read_timeout = read_timeout
        self.retries = retries
        self.minimum_interval = minimum_interval
        self.cache_ttl_seconds = cache_ttl_seconds
        self.circuit_threshold = circuit_threshold
        self.opener, self.sleep, self.clock, self.rng = opener, sleep, clock, rng

    def _cache_path(self, url: str) -> Path:
        return self.cache_dir / f"{hashlib.sha256(url.encode()).hexdigest()}.json"

    def _read_cache(self, url: str) -> dict[str, Any] | None:
        try:
            entry = json.loads(self._cache_path(url).read_text(encoding="utf-8"))
            if entry.get("url") != url or not isinstance(entry.get("body_b64"), str):
                return None
            return entry
        except (OSError, ValueError, TypeError):
            return None

    def _write_cache(self, path: Path, entry: dict[str, Any]) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with tempfile.NamedTemporaryFile(
                "w", encoding="utf-8", dir=path.parent, prefix=f".{path.name}.",
                suffix=".tmp", delete=False
            ) as stream:
                temporary = Path(stream.name)
                json.dump(entry, stream, sort_keys=True)
                stream.write("\n")
            temporary.replace(path)
        finally:
            if temporary is not None:
                temporary.unlink(missing_ok=True)

    def get(self, url: str, *, provider: str, accept: str = "application/json") -> dict[str, Any]:
        parsed = urlsplit(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("research requests require an absolute HTTPS URL")
        cached = self._read_cache(url)
        if cached:
            retrieved = datetime.fromisoformat(cached["retrieved_at_utc"])
            age = (datetime.now(timezone.utc) - retrieved).total_seconds()
            if 0 <= age < self.cache_ttl_seconds:
                body = base64.b64decode(cached["body_b64"])
                return {**cached["record"], "body": body, "cache": "fresh"}

        host = parsed.hostname.lower()
        with _HOST_LOCK:
            state = _HOST_STATE.setdefault(host, {"failures": 0, "open_until": 0.0, "last": 0.0})
            if state["open_until"] > self.clock():
                raise CircuitOpenError(provider, safe_url(url), state["open_until"] - self.clock())
        last_error: BaseException | str = "request failed"
        last_status: int | None = None
        retry_after = ""
        start = self.clock()
        for attempt in range(self.retries + 1):
            with _HOST_LOCK:
                state = _HOST_STATE[host]
                wait = self.minimum_interval - (self.clock() - state["last"])
                if wait > 0:
                    self.sleep(wait)
                state["last"] = self.clock()
            headers = {"Accept": accept, "User-Agent": "ErringtonGardeningResearch/1.0 (+https://github.com/smokydastona/gardening)"}
            if cached:
                if cached.get("etag"):
                    headers["If-None-Match"] = cached["etag"]
                if cached.get("last_modified"):
                    headers["If-Modified-Since"] = cached["last_modified"]
            request = Request(url, headers=headers)
            try:
                with self.opener(request, timeout=self.connect_timeout) as response:
                    response_file = getattr(response, "fp", None)
                    raw = getattr(response_file, "raw", None)
                    sock = getattr(raw, "_sock", None)
                    if sock is not None:
                        sock.settimeout(self.read_timeout)
                    body = response.read(10_000_001)
                    status = response.getcode()
                    response_headers = response.headers
                    final_url = safe_url(response.geturl())
                if len(body) > 10_000_000:
                    raise ResearchRequestError(provider, safe_url(url), "response_too_large", status)
                record = {
                    "provider": provider, "request_url": safe_url(url), "final_url": final_url,
                    "status": status, "content_type": response_headers.get("Content-Type", ""),
                    "response_bytes": len(body), "response_sha256": hashlib.sha256(body).hexdigest(),
                    "response_time_seconds": round(self.clock() - start, 3),
                    "retrieved_at_utc": utc_now(), "attempts": attempt + 1,
                    "retry_after": response_headers.get("Retry-After", ""),
                    "rate_limit_headers": {k: v for k, v in response_headers.items()
                                           if k.lower().startswith(("ratelimit", "x-ratelimit", "retry-after"))},
                    "error_class": "", "error": "",
                }
                entry = {
                    "url": url, "retrieved_at_utc": record["retrieved_at_utc"],
                    "etag": response_headers.get("ETag", ""),
                    "last_modified": response_headers.get("Last-Modified", ""),
                    "body_b64": base64.b64encode(body).decode("ascii"), "record": record,
                }
                self._write_cache(self._cache_path(url), entry)
                with _HOST_LOCK:
                    _HOST_STATE[host]["failures"] = 0
                    _HOST_STATE[host]["open_until"] = 0
                return {**record, "body": body, "cache": "refreshed"}
            except HTTPError as error:
                last_status = error.code
                retry_after = error.headers.get("Retry-After", "") if error.headers else ""
                if error.code == 304 and cached:
                    body = base64.b64decode(cached["body_b64"])
                    record = dict(cached["record"])
                    record.update(status=200, retrieved_at_utc=utc_now(), attempts=attempt + 1)
                    refreshed = {**cached, "retrieved_at_utc": record["retrieved_at_utc"], "record": record}
                    self._write_cache(self._cache_path(url), refreshed)
                    return {**record, "body": body, "cache": "revalidated"}
                last_error = error
                if error.code in TRANSIENT_STATUSES:
                    cooldown = _retry_after(retry_after, attempt, self.rng)
                    if error.code == 429 or cooldown > MAX_RETRY_WAIT_SECONDS:
                        with _HOST_LOCK:
                            state = _HOST_STATE[host]
                            state["open_until"] = max(state["open_until"], self.clock() + cooldown)
                    if cooldown > MAX_RETRY_WAIT_SECONDS:
                        break
                    if attempt < self.retries:
                        self.sleep(cooldown)
                        continue
                    break
                break
            except (URLError, OSError, TimeoutError) as error:
                last_error = error
                if attempt == self.retries:
                    break
                self.sleep(_retry_after(None, attempt, self.rng))
        category = classify_error(last_status, last_error)
        with _HOST_LOCK:
            state = _HOST_STATE[host]
            state["failures"] += 1
            if state["failures"] >= self.circuit_threshold:
                state["open_until"] = max(state["open_until"], self.clock() + 300)
        result = {
            "provider": provider, "request_url": safe_url(url), "final_url": "",
            "status": last_status, "content_type": "", "response_bytes": 0,
            "response_sha256": "", "response_time_seconds": round(self.clock() - start, 3),
            "retrieved_at_utc": utc_now(), "attempts": min(attempt + 1, self.retries + 1),
            "retry_after": retry_after, "rate_limit_headers": {},
            "error_class": category, "error": f"{type(last_error).__name__}: {last_error}",
            "cache": "stale" if cached else "miss",
        }
        return result
