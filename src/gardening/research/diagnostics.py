"""Independent network probes for public botanical institutions and APIs."""

from __future__ import annotations

import json
import socket
import ssl
import time
from pathlib import Path
from urllib.parse import urlsplit

from gardening.research.client import ResearchClient, utc_now
from gardening.research.providers import DIAGNOSTIC_ENDPOINTS


def diagnose(cache_dir: Path, *, timeout: float = 12.0) -> dict:
    client = ResearchClient(cache_dir, timeout=timeout, retries=0, minimum_interval=0.1,
                            cache_ttl_seconds=0)
    results = []
    for publisher, url in DIAGNOSTIC_ENDPOINTS.items():
        host = urlsplit(url).hostname or ""
        start = time.monotonic()
        try:
            socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
            dns = "resolved"
            dns_error = ""
        except OSError as error:
            dns, dns_error = "failed", f"{type(error).__name__}: {error}"
        try:
            response = client.get(url, provider=f"diagnostic:{publisher}", accept="*/*")
            error_class = response.get("error_class", "")
            tls = "failed" if error_class == "tls_error" else "not_tested" if dns == "failed" else "ok"
            status = response.get("status")
            if status == 403:
                availability = "access_denied"
            elif status == 404:
                availability = "not_found"
            elif status == 429:
                availability = "rate_limited"
            elif isinstance(status, int) and status >= 500:
                availability = "server_error"
            elif isinstance(status, int) and 200 <= status < 300:
                availability = "available"
            else:
                availability = error_class or "unavailable"
            results.append({
                "publisher": publisher, "hostname": host, "request_url": url,
                "http_status": status, "dns_outcome": dns, "dns_error": dns_error,
                "tls_outcome": tls, "content_type": response.get("content_type", ""),
                "response_size_bytes": response.get("response_bytes", 0),
                "response_time_seconds": round(time.monotonic() - start, 3),
                "rate_limit_headers": response.get("rate_limit_headers", {}),
                "retry_after": response.get("retry_after", ""),
                "authentication_required": (
                    False if availability == "available" else "unknown"
                ),
                "availability": availability, "error_class": error_class,
                "error": response.get("error", ""),
                "last_successful_access": response.get("retrieved_at_utc", "")
                if availability == "available" else "",
                "checked_at_utc": utc_now(), "verification_status": "connectivity_only",
            })
        except Exception as error:
            results.append({
                "publisher": publisher, "hostname": host, "request_url": url,
                "http_status": None, "dns_outcome": dns, "dns_error": dns_error,
                "tls_outcome": "failed" if isinstance(error, ssl.SSLError) else "unknown",
                "content_type": "", "response_size_bytes": 0,
                "response_time_seconds": round(time.monotonic() - start, 3),
                "rate_limit_headers": {}, "retry_after": "",
                "authentication_required": "unknown",
                "availability": "unavailable", "error_class": type(error).__name__,
                "error": f"{type(error).__name__}: {error}", "last_successful_access": "",
                "checked_at_utc": utc_now(), "verification_status": "connectivity_only",
            })
    return {"schema_version": 1, "checked_at_utc": utc_now(),
            "note": "Endpoint access does not verify source content, taxonomy, evidence, or rights.",
            "endpoints": results}


def write_diagnostics(report: dict, json_path: Path, markdown_path: Path) -> None:
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    lines = ["# Botanical network diagnostics", "",
             f"Checked: {report['checked_at_utc']}. Endpoint reachability is not evidence verification.", "",
             "| Publisher | HTTP | DNS | TLS | Availability | Time (s) | Error |",
             "|---|---:|---|---|---|---:|---|"]
    for row in report["endpoints"]:
        error = row["error"].replace("|", "\\|").replace("\n", " ")[:160]
        lines.append(f"| {row['publisher']} | {row['http_status'] or '—'} | {row['dns_outcome']} "
                     f"| {row['tls_outcome']} | {row['availability']} | "
                     f"{row['response_time_seconds']} | {error} |")
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
