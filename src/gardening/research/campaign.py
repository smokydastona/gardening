"""Resumable per-plant research discovery; output is always candidate-only."""

from __future__ import annotations

import csv
import hashlib
import json
import logging
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from gardening.illustrations.evidence import REQUIRED_TRAITS, keyify
from gardening.research.client import ResearchClient, utc_now
from gardening.research.providers import PROVIDERS, build_search_url

PROVIDER_ORDER = ("GBIF", "ITIS", "iNaturalist", "Crossref", "OpenAlex")
MANUAL_AUTHORITIES = ("POWO", "WFO", "E-Flora BC", "Burke Herbarium", "BC CDC")
BLOCKING_CLASSES = {"access_denied", "not_found", "rate_limited", "server_error",
                    "tls_error", "dns_error", "timeout", "network_error", "circuit_open"}
LOGGER = logging.getLogger(__name__)


def _read_registry(repo: Path) -> list[dict[str, str]]:
    with (repo / "plant_registry.csv").open(newline="", encoding="utf-8-sig") as stream:
        rows = list(csv.DictReader(stream))
    ids = [row.get("plant_id", "").strip() for row in rows]
    if not rows:
        raise ValueError("Plant registry is empty")
    if any(not value for value in ids) or len(set(ids)) != len(ids):
        raise ValueError("Plant registry has blank or duplicate stable IDs")
    return rows


def _load_dossier(repo: Path, row: dict[str, str]) -> tuple[dict[str, Any], Path]:
    path = repo / "botanical_evidence" / f"{keyify(row['display_name'])}.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        value = {}
    return value if isinstance(value, dict) else {}, path


def _candidate_sources(plant_id: str, dossier: dict[str, Any]) -> list[dict[str, Any]]:
    output = []
    for index, source in enumerate(dossier.get("candidate_sources", []), 1):
        if not isinstance(source, dict):
            continue
        output.append({
            "candidate_source_id": f"{plant_id}-existing-{index:03d}",
            "plant_id": plant_id,
            "publisher": source.get("publisher", ""),
            "title": source.get("title", ""),
            "exact_url": source.get("url", ""),
            "source_category": source.get("source_category", "existing_candidate_lead"),
            "potential_claims": source.get("supports", ""),
            "retrieved_at_utc": "",
            "retrieval_method": "existing_dossier_candidate_lead_not_retrieved",
            "http_status": None,
            "availability_status": "not_retrieved",
            "excerpt": "",
            "locator": "",
            "source_sha256": "",
            "review_status": "candidate_uninspected",
            "candidate_only_reason": source.get(
                "review_status", "Existing candidate lead has not been inspected or approved."
            ),
        })
    return output


def _records(provider: str, payload: Any, plant_id: str, result: dict[str, Any]) -> list[dict]:
    entries: list[dict] = []
    if provider == "GBIF" and isinstance(payload, dict) and payload.get("usageKey"):
        entries.append({
            "title": payload.get("scientificName", ""),
            "url": f"https://www.gbif.org/species/{payload['usageKey']}",
            "publisher": "GBIF",
            "supports": "taxonomy name match only; no morphology",
        })
    elif provider == "ITIS" and isinstance(payload, dict):
        for item in payload.get("scientificNames", [])[:10]:
            tsn = item.get("tsn")
            if tsn:
                entries.append({
                    "title": item.get("combinedName", ""),
                    "url": f"https://www.itis.gov/servlet/SingleRpt/SingleRpt?search_topic=TSN&search_value={tsn}",
                    "publisher": "ITIS",
                    "supports": "taxonomic name candidate",
                })
    elif provider == "iNaturalist" and isinstance(payload, dict):
        for item in payload.get("results", [])[:10]:
            taxon_id = item.get("id")
            if taxon_id:
                entries.append({
                    "title": item.get("name", ""),
                    "url": f"https://www.inaturalist.org/taxa/{taxon_id}",
                    "publisher": "iNaturalist",
                    "supports": "taxon discovery only; observations and identifications require review",
                })
    elif provider == "Crossref" and isinstance(payload, dict):
        for item in payload.get("message", {}).get("items", [])[:5]:
            doi = item.get("DOI")
            if doi:
                title = item.get("title") or [""]
                entries.append({
                    "title": title[0] if title else "",
                    "url": "https://doi.org/" + doi,
                    "publisher": item.get("publisher", "Crossref metadata"),
                    "supports": "literature discovery candidate; inspect full source",
                })
    elif provider == "OpenAlex" and isinstance(payload, dict):
        for item in payload.get("results", [])[:5]:
            location = item.get("primary_location") or {}
            url = location.get("landing_page_url") or item.get("doi") or item.get("id")
            if url:
                entries.append({
                    "title": item.get("title", ""),
                    "url": url,
                    "publisher": (location.get("source") or {}).get("display_name", "OpenAlex indexed source"),
                    "supports": "literature discovery candidate; inspect publisher source",
                })
    result_sources = []
    for index, item in enumerate(entries, 1):
        result_sources.append({
            "candidate_source_id": f"{plant_id}-{provider.casefold()}-{index:03d}-"
                                   f"{hashlib.sha256(item['url'].encode()).hexdigest()[:10]}",
            "plant_id": plant_id,
            "publisher": item["publisher"],
            "title": item["title"],
            "exact_url": item["url"],
            "source_category": PROVIDERS[provider]["kind"],
            "potential_claims": item["supports"],
            "retrieved_at_utc": result.get("retrieved_at_utc", ""),
            "retrieval_method": "official_public_api_candidate_discovery",
            "http_status": result.get("status"),
            "availability_status": "retrieved_metadata_only" if result.get("status") == 200 else "not_retrieved",
            "excerpt": "",
            "locator": "",
            "source_sha256": result.get("response_sha256", ""),
            "review_status": "candidate_uninspected",
            "candidate_only_reason": "API discovery metadata is not inspected claim evidence.",
        })
    return result_sources


def _plant_result(
    repo: Path, row: dict[str, str], client: ResearchClient, *, research_at: str,
    offline: bool = False, previous_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    plant_id = row["plant_id"].strip()
    dossier, dossier_path = _load_dossier(repo, row)
    name = row.get("latin_name", "").strip()
    if not name:
        name = row.get("display_name", "").strip()
    providers: dict[str, Any] = {}
    sources = _candidate_sources(plant_id, dossier)
    if offline:
        seed = _relay_taxonomy_candidate(repo, plant_id)
        if seed:
            raw = seed.get("candidate", {})
            match = raw.get("match", {})
            summary = {
                "scientificName": match.get("scientific_name"),
                "canonicalName": match.get("canonical_name"),
                "rank": match.get("rank"),
                "status": match.get("taxonomic_status"),
                "matchType": match.get("match_type"),
                "confidence": match.get("confidence"),
                "family": match.get("family"),
                "usageKey": match.get("usage_key"),
                "acceptedUsageKey": None,
            }
            provider_result = {
                "provider": "GBIF", "status": raw.get("http_status"),
                "retrieved_at_utc": raw.get("retrieved_at_utc", ""),
                "response_sha256": raw.get("response_sha256", ""),
                "payload_summary": summary, "candidate_only": True,
                "provenance": "existing checked-in research relay result",
            }
            providers["GBIF"] = provider_result
            for authority in MANUAL_AUTHORITIES:
                providers[authority] = {
                    "status": None,
                    "availability_status": "not_queried",
                    "error_class": "manual_review_required",
                    "error": "No documented public API configured; inspect the official authority manually.",
                    "candidate_only": True,
                }
            sources.extend(_records("GBIF", {
                "usageKey": summary.get("usageKey"),
                "scientificName": summary.get("scientificName")
            }, plant_id, provider_result))
        return {
            "schema_version": 1, "plant_id": plant_id, "common_name": row.get("display_name", ""),
            "current_scientific_name": name, "dossier_path": str(dossier_path.relative_to(repo)),
            "research_run_at_utc": research_at,
            "research_status": "local_candidate_inventory_complete",
            "candidate_only": True, "production_sources_modified": False,
            "providers": providers, "candidate_sources": sources,
            "taxonomy_adjudication": "requires_human_review",
            "human_verification": "not_performed", "illustration_authorization": "not_authorized",
        }
    for provider in PROVIDER_ORDER:
        url = build_search_url(provider, name)
        previous = (previous_result or {}).get("providers", {}).get(provider, {})
        if (
            previous.get("status") == 200 and not previous.get("error_class")
            and previous.get("schema_status") == "parsed"
        ):
            providers[provider] = previous
            sources.extend(
                source for source in (previous_result or {}).get("candidate_sources", [])
                if source.get("candidate_source_id", "").startswith(
                    f"{plant_id}-{provider.casefold()}-"
                )
            )
            continue
        try:
            if previous.get("error_class") in {"schema_error", "cache_integrity_error"}:
                retrieved = client.get(url, provider=provider, refresh=True)
            else:
                retrieved = client.get(url, provider=provider)
        except Exception as error:
            retrieved = {
                "provider": provider, "request_url": url, "status": None, "content_type": "",
                "response_bytes": 0, "response_sha256": "", "retrieved_at_utc": utc_now(),
                "attempts": 0, "retry_after": "", "rate_limit_headers": {},
                "error_class": getattr(error, "category", type(error).__name__),
                "error": f"{type(error).__name__}: {error}", "cache": "miss",
                "retry_in_seconds": getattr(error, "remaining_seconds", None),
            }
        body = retrieved.pop("body", b"")
        payload: Any = None
        if body and retrieved.get("status") == 200:
            try:
                payload = json.loads(body)
            except (UnicodeDecodeError, json.JSONDecodeError):
                retrieved["error_class"] = "schema_error"
                retrieved["error"] = "Provider response was not valid JSON."
        providers[provider] = {
            **retrieved,
            "request_url": retrieved.get("request_url", url),
            "response_sha256": hashlib.sha256(body).hexdigest() if body else retrieved.get("response_sha256", ""),
            "schema_status": "parsed" if payload is not None else "not_parsed",
            "candidate_only": True,
            "payload_summary": _summary(provider, payload),
        }
        sources.extend(_records(provider, payload, plant_id, retrieved))
    for authority in MANUAL_AUTHORITIES:
        providers[authority] = {
            "status": None,
            "availability_status": "not_queried",
            "error_class": "manual_review_required",
            "error": "No documented public API configured; inspect the official authority manually.",
            "candidate_only": True,
        }
    return {
        "schema_version": 1,
        "plant_id": plant_id,
        "common_name": row.get("display_name", ""),
        "current_scientific_name": name,
        "dossier_path": str(dossier_path.relative_to(repo)),
        "research_run_at_utc": research_at,
        "research_status": "candidate_discovery_complete",
        "candidate_only": True,
        "production_sources_modified": False,
        "providers": providers,
        "candidate_sources": sources,
        "taxonomy_adjudication": "requires_human_review",
        "human_verification": "not_performed",
        "illustration_authorization": "not_authorized",
    }


def _summary(provider: str, payload: Any) -> dict[str, Any]:
    if not isinstance(payload, dict):
        return {}
    if provider == "GBIF":
        return {key: payload.get(key) for key in
                ("scientificName", "canonicalName", "rank", "status", "matchType", "confidence",
                 "family", "usageKey", "acceptedUsageKey")}
    if provider == "ITIS":
        return {"scientific_names": payload.get("scientificNames", [])[:10]}
    if provider == "iNaturalist":
        return {"results": [
            {key: item.get(key) for key in ("id", "name", "rank", "preferred_common_name")}
            for item in payload.get("results", [])[:10]
        ]}
    if provider == "Crossref":
        return {"items": [
            {key: item.get(key) for key in ("DOI", "title", "publisher", "published")}
            for item in payload.get("message", {}).get("items", [])[:5]
        ]}
    if provider == "OpenAlex":
        return {"results": [
            {key: item.get(key) for key in ("id", "doi", "title", "publication_year")}
            for item in payload.get("results", [])[:5]
        ]}
    return {}


def _relay_taxonomy_candidate(repo: Path, plant_id: str) -> dict[str, Any] | None:
    relay_root = repo / "research_evidence" / "relay"
    for path in sorted(relay_root.glob("*/gbif_taxonomy_candidates.json"), reverse=True):
        try:
            report = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        result = next((item for item in report.get("results", [])
                       if item.get("plant_id") == plant_id), None)
        if result:
            return result
    return None


def _atomic_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n", encoding="utf-8")
    temporary.replace(path)


def select_plants(
    repo: Path,
    *,
    mode: str = "all",
    plant_id: str = "",
    batch_index: int = 0,
    batch_size: int = 10,
) -> list[dict[str, str]]:
    rows = _read_registry(repo)
    if mode == "single":
        rows = [row for row in rows if row["plant_id"] == plant_id]
        if not rows:
            raise ValueError(f"Unknown plant ID: {plant_id}")
    elif mode == "named_batch":
        if batch_index < 0:
            raise ValueError("batch_index must be non-negative")
        rows = rows[batch_index * batch_size:(batch_index + 1) * batch_size]
    elif mode == "failed_only":
        rows = [r for r in rows if _needs_research(repo, r, failed=True)]
    elif mode == "taxonomy_conflicts":
        rows = [r for r in rows if _needs_research(repo, r, taxonomy=True)]
    elif mode == "missing_morphology":
        rows = [r for r in rows if _needs_research(repo, r, morphology=True)]
    elif mode == "missing_regional":
        rows = [r for r in rows if _needs_research(repo, r, regional=True)]
    elif mode != "all":
        raise ValueError(f"Unknown research mode: {mode}")
    if mode != "named_batch":
        rows = rows[batch_index * batch_size:(batch_index + 1) * batch_size]
    return rows


def _needs_research(repo: Path, row: dict[str, str], **flags: bool) -> bool:
    dossier, _ = _load_dossier(repo, row)
    if flags.get("failed"):
        record = repo / "research" / "candidate_records" / f"{row['plant_id']}.json"
        if not record.is_file():
            return True
        try:
            result = json.loads(record.read_text())
            if result.get("error_class"):
                return True
            providers = result.get("providers", {})
            return any(p.get("error_class") not in ("", "manual_review_required")
                       for p in providers.values())
        except (OSError, ValueError):
            return True
    if flags.get("taxonomy"):
        return dossier.get("taxon_verified") is not True
    if flags.get("morphology"):
        traits = dossier.get("diagnostic_traits", {})
        return any(not str(traits.get(key, "")).strip() for key in REQUIRED_TRAITS)
    if flags.get("regional"):
        return not any("regional" in str(item.get("source_category", "")).lower()
                       for item in dossier.get("sources", []) if isinstance(item, dict))
    return True


def run_campaign(
    repo: Path,
    *,
    mode: str = "all",
    plant_id: str = "",
    batch_index: int = 0,
    batch_size: int = 10,
    resume_run_id: str = "",
    cache_dir: Path | None = None,
    offline: bool = False,
    retry_failed: bool = False,
) -> dict[str, Any]:
    repo = Path(repo)
    retry_failed = retry_failed or mode == "failed_only"
    if batch_size <= 0 or batch_index < 0:
        raise ValueError("batch size must be positive and batch index non-negative")
    run_id = resume_run_id or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:8]
    run_dir = repo / "research" / "research_runs" / run_id
    checkpoint_path = run_dir / "checkpoint.json"
    checkpoint = {}
    if resume_run_id and checkpoint_path.is_file():
        checkpoint = json.loads(checkpoint_path.read_text(encoding="utf-8"))
    completed = checkpoint.get("completed_plant_ids", [])
    selected_ids = checkpoint.get("selected_plant_ids")
    if selected_ids is None:
        selected_ids = [
            row["plant_id"] for row in select_plants(
                repo, mode=mode, plant_id=plant_id, batch_index=0,
                batch_size=len(_read_registry(repo)),
            )
        ]
    selected_rows = {row["plant_id"]: row for row in _read_registry(repo)}
    rows = [
        selected_rows[plant_id]
        for plant_id in selected_ids[batch_index * batch_size:(batch_index + 1) * batch_size]
    ]
    research_at = checkpoint.get("started_at_utc", utc_now())
    client = ResearchClient(cache_dir or repo / "build" / "research" / "http-cache",
                            minimum_interval=0.25, cache_ttl_seconds=7 * 86400)
    failures: list[dict[str, str]] = checkpoint.get("failed_requests", [])
    failure_history = checkpoint.get("failure_history", list(failures))
    retry_ids = {failure["plant_id"] for failure in failures}
    for row in rows:
        if row["plant_id"] in completed and not (
            retry_failed and row["plant_id"] in retry_ids
        ):
            continue
        output = repo / "research" / "candidate_records" / f"{row['plant_id']}.json"
        previous_result = None
        if retry_failed and output.is_file():
            try:
                previous_result = json.loads(output.read_text(encoding="utf-8"))
                if not isinstance(previous_result, dict):
                    raise ValueError("previous candidate record is not an object")
            except (OSError, ValueError) as error:
                LOGGER.error(
                    "%s: cannot reuse previous candidate record; re-fetching providers: %s",
                    row["plant_id"], error,
                )
                failure_history.append({
                    "plant_id": row["plant_id"], "provider": "campaign",
                    "error_class": "invalid_previous_record", "error": str(error),
                    "recorded_at_utc": utc_now(),
                })
                previous_result = None
        try:
            result = _plant_result(
                repo, row, client, research_at=utc_now(), offline=offline,
                previous_result=previous_result,
            )
        except Exception as error:
            result = {
                "schema_version": 1, "plant_id": row["plant_id"], "common_name": row["display_name"],
                "current_scientific_name": row.get("latin_name", ""),
                "research_run_at_utc": utc_now(), "research_status": "research_failed",
                "candidate_only": True, "production_sources_modified": False,
                "providers": {}, "candidate_sources": _candidate_sources(row["plant_id"], _load_dossier(repo, row)[0]),
                "error_class": type(error).__name__, "error": str(error),
                "human_verification": "not_performed", "illustration_authorization": "not_authorized",
            }
        _atomic_json(output, result)
        if row["plant_id"] not in completed:
            completed.append(row["plant_id"])
        failures = [failure for failure in failures if failure["plant_id"] != row["plant_id"]]
        if result.get("error_class"):
            failure = {
                "plant_id": row["plant_id"], "provider": "campaign",
                "error_class": result["error_class"], "url": "",
            }
            failures.append(failure)
            failure_history.append({**failure, "recorded_at_utc": utc_now()})
        for name, response in result.get("providers", {}).items():
            if response.get("error_class") and response.get("error_class") != "manual_review_required":
                failure = {"plant_id": row["plant_id"], "provider": name,
                           "error_class": response["error_class"],
                           "url": response.get("request_url", "")}
                failures.append(failure)
                failure_history.append({
                    **failure, "recorded_at_utc": utc_now(),
                    "retry_after": response.get("retry_after", ""),
                    "retry_in_seconds": response.get("retry_in_seconds"),
                })
        checkpoint = {
            "schema_version": 1, "run_id": run_id, "mode": mode,
            "started_at_utc": research_at, "updated_at_utc": utc_now(),
            "completed_plant_ids": completed, "failed_requests": failures,
            "failure_history": failure_history,
            "selected_plant_ids": selected_ids,
            "candidate_only": True,
        }
        _atomic_json(checkpoint_path, checkpoint)
    return {"run_id": run_id, "processed": len(rows), "completed_plant_ids": completed,
            "failed_requests": failures, "checkpoint": str(checkpoint_path.relative_to(repo))}
