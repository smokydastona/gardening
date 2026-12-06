#!/usr/bin/env python3
"""Check candidate research URLs from an independently networked runner."""

import argparse
import concurrent.futures
import datetime
import hashlib
import json
import math
import re
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.request
from collections import defaultdict
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urlsplit

LIBRARY = Path(__file__).parent / "docs" / "RESEARCH_LIBRARY.md"
CACHE_DIR = Path("build/research/link-cache")
CACHE_TTL_SECONDS = 7 * 86400
ADDITIONAL_URLS = (
    "https://pollinatorpartnership.ca/assets/generalFiles/E.Vancouver.Isl.2017.pdf",
    "https://climate.weather.gc.ca/climate_normals/results_1981_2010_e.html?"
    "searchType=stnName&txtStationName=Nanaimo&searchMethod=contains"
    "&txtCentralLatMin=0&txtCentralLatSec=0&txtCentralLongMin=0"
    "&txtCentralLongSec=0&climate_id=1025370&dispBack=0",
    "https://open.canada.ca/data/en/dataset/adda404d-93e4-48e9-b6bf-5d1d3952ff22",
    "https://api.gbif.org/v1/species/match?name=Arugula",
)


def candidate_urls(text):
    urls = re.findall(r"https?://[^\s|<>)]+", text)
    return list(dict.fromkeys([*urls, *ADDITIONAL_URLS]))


def check_url(url):
    result = {"url": url}
    request = urllib.request.Request(
        url, headers={"User-Agent": "ErringtonEncyclopediaSourceCheck/1.0"}
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            response.read(1)
            result.update(
                status="reachable" if 200 <= response.status < 300 else "http-error",
                http_status=response.status,
                final_url=response.geturl(),
                content_type=response.headers.get_content_type(),
            )
    except urllib.error.HTTPError as error:
        result.update(
            status="http-error",
            http_status=error.code,
            final_url=error.geturl(),
            error=str(error),
        )
        if error.headers and error.headers.get("Retry-After"):
            result["retry_after"] = error.headers["Retry-After"]
        error.close()
    except urllib.error.URLError as error:
        result.update(
            status="dns-error" if isinstance(error.reason, socket.gaierror) else "network-error",
            error=str(error.reason),
        )
    except (TimeoutError, OSError) as error:
        result.update(status="network-error", error=str(error))
    return result


def _cache_path(cache_dir, url):
    return cache_dir / (hashlib.sha256(url.encode("utf-8")).hexdigest() + ".json")


def _cached_success(cache_dir, url, now, ttl_seconds):
    path = _cache_path(cache_dir, url)
    if not path.exists():
        return None
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
        checked = datetime.datetime.fromisoformat(entry["checked_at_utc"])
        if checked.tzinfo is None:
            return None
        age = (now - checked).total_seconds()
        if (
            entry["url"] != url
            or entry["status"] != "reachable"
            or not isinstance(entry["http_status"], int)
            or not 200 <= entry["http_status"] < 300
            or not isinstance(entry["final_url"], str)
            or not entry["final_url"]
            or not 0 <= age < ttl_seconds
        ):
            return None
    except (OSError, ValueError, TypeError, KeyError):
        return None
    return {**entry, "cache": "fresh"}


def _write_json(cache_dir, path, value):
    cache_dir.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(
            "w", encoding="utf-8", dir=cache_dir, prefix=".link-", delete=False
        ) as stream:
            temporary = Path(stream.name)
            json.dump(value, stream, sort_keys=True)
            stream.write("\n")
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def _cooldown_path(cache_dir, host):
    digest = hashlib.sha256(host.encode("utf-8")).hexdigest()
    return cache_dir / f"host-{digest}.json"


def _cooldown_until(cache_dir, host):
    path = _cooldown_path(cache_dir, host)
    if not path.exists():
        return None
    try:
        entry = json.loads(path.read_text(encoding="utf-8"))
        until = datetime.datetime.fromisoformat(entry["retry_at_utc"])
        if entry["host"] != host or until.tzinfo is None:
            raise ValueError("invalid host cooldown")
        return until
    except (OSError, KeyError, TypeError, ValueError) as error:
        raise ValueError(f"Invalid host cooldown in {path}: {error}") from error


def _retry_after_seconds(value, now):
    if not value:
        return 60.0
    try:
        seconds = float(value)
        return max(0.0, seconds) if math.isfinite(seconds) else 60.0
    except ValueError:
        try:
            parsed = parsedate_to_datetime(value)
            return max(0.0, (parsed - now).total_seconds())
        except (TypeError, ValueError, OverflowError):
            return 60.0


def check_host(urls, cache_dir, ttl_seconds, refresh=False, sleep=time.sleep):
    """Check one host serially; never replay an expired or failed check as success."""
    results = []
    host = urlsplit(urls[0]).hostname or ""
    cooldown = _cooldown_until(cache_dir, host)
    for url in urls:
        now = datetime.datetime.now(datetime.timezone.utc)
        cached = None if refresh else _cached_success(cache_dir, url, now, ttl_seconds)
        if cached is not None:
            results.append(cached)
            continue
        if cooldown and now < cooldown:
            results.append({
                "url": url, "status": "deferred-host",
                "error": "An earlier request to this host requested a retry later.",
                "recorded_at_utc": now.isoformat(), "cache": "miss",
                "retry_at_utc": cooldown.isoformat(),
            })
            continue
        for attempt in range(3):
            if attempt:
                sleep(2 ** (attempt - 1))
            result = check_url(url)
            if result["status"] == "reachable":
                break
            if result.get("http_status") == 429:
                result["retry_after_seconds"] = _retry_after_seconds(
                    result.get("retry_after"), now
                )
                break
            if result["status"] not in {"network-error", "dns-error"} and result.get(
                "http_status"
            ) not in {408, 500, 502, 503, 504}:
                break
            if result.get("retry_after"):
                result["retry_after_seconds"] = _retry_after_seconds(result["retry_after"], now)
                break
        if "retry_after_seconds" in result:
            try:
                cooldown = now + datetime.timedelta(seconds=result["retry_after_seconds"])
            except OverflowError:
                cooldown = datetime.datetime.max.replace(tzinfo=datetime.timezone.utc)
            _write_json(cache_dir, _cooldown_path(cache_dir, host), {
                "host": host, "retry_at_utc": cooldown.isoformat(),
            })
        result["checked_at_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
        result["attempts"] = attempt + 1
        result["cache"] = "miss"
        path = _cache_path(cache_dir, url)
        if result["status"] == "reachable" and 200 <= result["http_status"] < 300:
            _write_json(cache_dir, path, result)
        else:
            path.unlink(missing_ok=True)
        results.append(result)
        sleep(0.5)
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache-dir", type=Path, default=CACHE_DIR)
    parser.add_argument("--cache-ttl-days", type=float, default=7)
    parser.add_argument("--refresh", action="store_true", help="Bypass cached successful checks.")
    args = parser.parse_args()
    if not math.isfinite(args.cache_ttl_days) or args.cache_ttl_days < 0:
        parser.error("--cache-ttl-days must be non-negative")
    args.cache_dir.mkdir(parents=True, exist_ok=True)
    urls = candidate_urls(LIBRARY.read_text(encoding="utf-8"))
    hosts = defaultdict(list)
    for url in urls:
        hosts[urlsplit(url).hostname or ""].append(url)
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        groups = list(executor.map(
            lambda group: check_host(
                group, args.cache_dir, args.cache_ttl_days * 86400, args.refresh
            ),
            hosts.values(),
        ))
    by_url = {result["url"]: result for group in groups for result in group}
    results = [by_url[url] for url in urls]
    report = {
        "checked_at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "note": "Reachability is not evidence that a source supports a claim.",
        "results": results,
    }
    output = Path("build/research-link-check.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    for result in results:
        detail = result.get("http_status", result.get("error", ""))
        print(f"{result['status']}: {result['url']} ({detail})")
    print(f"Report: {output}")
    return int(any(result["status"] != "reachable" for result in results))


if __name__ == "__main__":
    sys.exit(main())
