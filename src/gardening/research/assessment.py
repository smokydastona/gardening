"""Inspect an exact GBIF taxon record without promoting a search result to evidence."""

from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime, timezone
from typing import Any

from gardening.research.client import ResearchClient

GBIF_BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"


def assess_gbif_taxon(
    client: ResearchClient, taxon_key: int, expected_name: str
) -> dict[str, Any]:
    """Fetch and interpret a GBIF backbone record; this is not dossier authorization."""
    if isinstance(taxon_key, bool) or not isinstance(taxon_key, int) or taxon_key <= 0:
        raise ValueError("GBIF taxon key must be a positive integer")
    if not isinstance(expected_name, str) or not expected_name.strip():
        raise ValueError("expected taxon name is required")
    url = f"https://api.gbif.org/v1/species/{taxon_key}"
    response = client.get(url, provider="GBIF")
    body = response.get("body")
    problems: list[str] = []
    if response.get("status") != 200:
        return {
            "provider": "GBIF",
            "url": url,
            "retrieved_at_utc": response.get("retrieved_at_utc"),
            "http_status": response.get("status"),
            "error_class": response.get("error_class") or "http_error",
            "cache": response.get("cache"),
            "expected_name": expected_name,
            "record_supports_exact_accepted_name": False,
            "problems": ["record retrieval did not succeed"],
        }
    if response.get("request_url") != url or response.get("final_url") != url:
        problems.append("record URL or redirect does not match the requested GBIF record")
    if not isinstance(body, bytes):
        body = b""
        problems.append("record response body is missing")
    digest = hashlib.sha256(body).hexdigest()
    if response.get("response_sha256") != digest:
        problems.append("record response SHA-256 mismatch")
    content_type = str(response.get("content_type", "")).split(";", 1)[0].strip().lower()
    if content_type != "application/json":
        problems.append("record response is not JSON")
    try:
        record = json.loads(body)
    except (UnicodeDecodeError, json.JSONDecodeError):
        record = None
        problems.append("record response is invalid JSON")
    if not isinstance(record, dict):
        record = {}
        problems.append("record is not a JSON object")
    if record.get("key") != taxon_key or isinstance(record.get("key"), bool):
        problems.append("record key does not match the requested taxon")
    if record.get("datasetKey") != GBIF_BACKBONE:
        problems.append("record is not from the GBIF backbone taxonomy")
    if record.get("kingdom") != "Plantae":
        problems.append("record is not identified as a plant")
    canonical = record.get("canonicalName")
    if not isinstance(canonical, str) or canonical.strip().casefold() != expected_name.strip().casefold():
        problems.append("record name does not match the requested taxon concept")
    rank = record.get("rank")
    if rank not in {"SPECIES", "SUBSPECIES", "VARIETY", "FORM"}:
        problems.append("record rank does not establish a species-or-below concept")
    if record.get("taxonomicStatus") != "ACCEPTED":
        problems.append("GBIF does not record this name as accepted")
    for field in ("scientificName", "authorship", "family"):
        if not isinstance(record.get(field), str) or not record[field].strip():
            problems.append(f"record does not provide {field}")
    retrieved_at = response.get("retrieved_at_utc")
    if not isinstance(retrieved_at, str) or not re.fullmatch(
        r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|\+00:00)",
        retrieved_at,
    ):
        problems.append("retrieval timestamp is missing or malformed")
    else:
        try:
            if datetime.fromisoformat(retrieved_at.replace("Z", "+00:00")) > datetime.now(timezone.utc):
                problems.append("retrieval timestamp is in the future")
        except ValueError:
            problems.append("retrieval timestamp is invalid")
    fields = ("key", "canonicalName", "scientificName", "authorship", "family",
              "rank", "taxonomicStatus", "kingdom", "datasetKey")
    try:
        response_text = body.decode("utf-8")
    except UnicodeDecodeError:
        response_text = None
    return {
        "provider": "GBIF",
        "url": url,
        "retrieved_at_utc": retrieved_at,
        "http_status": response.get("status"),
        "response_sha256": digest,
        "response_text": response_text,
        "cache": response.get("cache"),
        "expected_name": expected_name,
        "record": {field: record.get(field) for field in fields},
        "record_supports_exact_accepted_name": not problems,
        "problems": problems,
        "limitations": [
            "One GBIF record does not establish independent corroboration or synonymy.",
            "This assessment does not establish morphology, safety, image rights, "
            "or authorization for publication or illustration.",
        ],
    }
