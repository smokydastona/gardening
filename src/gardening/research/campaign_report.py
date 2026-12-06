"""Generate plant-by-plant audit, conflict, blocker and source-integrity reports."""

from __future__ import annotations

import json
import re
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from PIL import Image

from gardening.illustrations.evidence import (
    _approved_review,
    check_evidence,
    keyify,
    read_registry,
    sha256_file,
)

MORPHOLOGY_FIELDS = (
    "growth_habit", "mature_height", "mature_spread", "root_or_storage_structure",
    "stem_characteristics", "leaf_arrangement", "leaf_morphology", "leaf_margins",
    "leaf_venation", "leaf_texture", "flower_structure", "inflorescence", "flower_colour",
    "flowering_period", "fruit_or_seed_structure", "seed_characteristics",
    "diagnostic_features", "seasonal_changes",
)


def _read_dossier(repo: Path, row: dict[str, str]) -> dict[str, Any]:
    path = repo / "botanical_evidence" / f"{keyify(row['display_name'])}.json"
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}


def audit_rows(repo: Path) -> list[dict[str, Any]]:
    rows = []
    registry = read_registry(repo)
    queue_path = repo / "plant_illustrations" / "manifests" / "reference_review_queue.json"
    try:
        image_queue = json.loads(queue_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        image_queue = []
    for registry_row in registry:
        dossier = _read_dossier(repo, registry_row)
        check = check_evidence(dossier, registry_row, repo)
        assessment = check.assessment or {}
        traits = dossier.get("diagnostic_traits", {})
        traits = traits if isinstance(traits, dict) else {}
        production = dossier.get("sources", [])
        production = production if isinstance(production, list) else []
        accepted = [
            item for item in production
            if isinstance(item, dict)
            and item.get("review_status") == "human-reviewed-approved"
            and _approved_review(item.get("review"), required_scope="source_claims")
        ]
        automated_sources = [
            item for item in assessment.get("sources", [])
            if isinstance(item, dict) and item.get("accepted")
        ]
        publishers = {
            item.get("independence_key") or item.get("publisher_id")
            for item in [*accepted, *automated_sources]
            if item.get("independence_key") or item.get("publisher_id")
        }
        refs = dossier.get("reference_images", [])
        refs = refs if isinstance(refs, list) else []
        queue_refs = [
            item for item in image_queue if isinstance(item, dict)
            and keyify(str(item.get("plant_key", ""))) == keyify(registry_row["display_name"])
        ] if isinstance(image_queue, list) else []
        all_refs = [*refs, *queue_refs]
        photo_paths = {
            str(item.get("path", "")) for item in all_refs
            if isinstance(item, dict) and item.get("path")
            and (repo / str(item["path"])).is_file()
        }
        human = dossier.get("human_verification", {})
        human_ok = (
            dossier.get("taxon_verified") is True
            and _approved_review(human, required_scope="taxonomy_and_morphology")
        )
        automated_tier = assessment.get("classification", "")
        taxonomy_is_automated = automated_tier in {"tier_1", "tier_2"}
        rank = dossier.get("taxonomic_rank", "")
        status = (
            f"illustration_eligible_{automated_tier}"
            if not check.problems and taxonomy_is_automated else
            "eligible_for_candidate_generation" if not check.problems else "blocked"
        )
        trait_status = assessment.get("trait_status", {})
        if isinstance(trait_status, dict) and trait_status:
            documented_traits = sum(
                value in {"documented", "not_applicable"} for value in trait_status.values()
            )
            trait_coverage = f"{documented_traits}/{len(MORPHOLOGY_FIELDS)}"
        else:
            trait_coverage = (
                f"{sum(bool(str(traits.get(key, '')).strip()) for key in MORPHOLOGY_FIELDS)}"
                f"/{len(MORPHOLOGY_FIELDS)}"
            )
        candidate_record = repo / "research" / "candidate_records" / f"{registry_row['plant_id']}.json"
        try:
            research_record = json.loads(candidate_record.read_text(encoding="utf-8"))
            researched_at = research_record.get("research_run_at_utc", "")
            candidates = [
                *dossier.get("candidate_sources", []),
                *research_record.get("candidate_sources", []),
            ]
            candidate_keys = {
                item.get("exact_url") or item.get("url") or item.get("candidate_source_id")
                for item in candidates if isinstance(item, dict)
            }
        except (OSError, ValueError):
            researched_at = ""
            candidate_keys = {
                item.get("exact_url") or item.get("url") or item.get("candidate_source_id")
                for item in dossier.get("candidate_sources", []) if isinstance(item, dict)
            }
        rows.append({
            "plant_id": registry_row["plant_id"],
            "common_name": registry_row["display_name"],
            "current_scientific_name": registry_row.get("latin_name", ""),
            "accepted_name": dossier.get("accepted_name", ""),
            "taxonomic_authority": dossier.get("taxonomic_authority", ""),
            "taxonomic_rank": rank,
            "taxonomy_status": (
                f"automatically_assessed_{automated_tier}" if taxonomy_is_automated
                else "human_verified" if human_ok else "unverified"
            ),
            "candidate_source_count": len(candidate_keys - {None, ""}),
            "accepted_source_count": len(accepted) + len(automated_sources),
            "independent_publisher_count": len(publishers),
            "morphological_trait_coverage": trait_coverage,
            "evidence_classification": automated_tier or "legacy_human_review",
            "evidence_confidence": assessment.get("confidence", ""),
            "evidence_completeness": assessment.get("completeness", ""),
            "publication_eligible": assessment.get("publication_eligible", False),
            "illustration_eligible": assessment.get("illustration_eligible", False),
            "reference_photo_count": len(photo_paths),
            "rights_review_status": (
                "automatically_cleared" if taxonomy_is_automated and not assessment.get("image_issues")
                else "requires_targeted_review" if taxonomy_is_automated
                else "cleared" if all_refs and all(
                isinstance(ref, dict) and _approved_review(ref.get("rights_review"),
                                                           required_scope="image_rights")
                for ref in all_refs) else "unreviewed"
            ),
            "human_verification_status": (
                "not_required_automated_assessment" if taxonomy_is_automated
                else "recorded" if human_ok else "not_verified"
            ),
            "evidence_gate_status": status,
            "blocking_reasons": list(check.problems),
            "targeted_review_queue": assessment.get("review_queue", []),
            "last_researched_at": researched_at,
        })
    return rows


def taxonomy_conflicts(repo: Path) -> list[dict[str, Any]]:
    rows = []
    for registry_row in read_registry(repo):
        dossier = _read_dossier(repo, registry_row)
        candidate_path = repo / "research" / "candidate_records" / f"{registry_row['plant_id']}.json"
        try:
            candidate = json.loads(candidate_path.read_text(encoding="utf-8"))
            gbif = candidate.get("providers", {}).get("GBIF", {}).get("payload_summary", {})
        except (OSError, ValueError):
            gbif = {}
        current = registry_row.get("latin_name", "").strip()
        match = gbif.get("canonicalName") or ""
        rank = str(gbif.get("rank") or "")
        status = str(gbif.get("status") or "")
        check = check_evidence(dossier, registry_row, repo)
        auto_assessed = (
            check.assessment
            and check.assessment.get("classification") in {"tier_1", "tier_2"}
        )
        conflict = bool(match and current.casefold() != match.casefold())
        reasons = []
        if not gbif and not auto_assessed:
            reasons.append("GBIF cross-check not yet available in current candidate record")
        if conflict and not auto_assessed:
            reasons.append("GBIF canonical name differs from registry candidate; adjudication required")
        if status and status != "ACCEPTED" and not auto_assessed:
            reasons.append(f"GBIF status is {status}")
        if rank in {"FAMILY", "GENUS", "ORDER", "CLASS", "PHYLUM", "KINGDOM"} and not auto_assessed:
            reasons.append(f"GBIF match rank {rank} is not species-level")
        if (
            current and not dossier.get("taxon_verified")
            and not auto_assessed
        ):
            reasons.append("no human taxonomic adjudication recorded")
        if conflict and auto_assessed:
            reasons.append(
                "Registry name is retained as the original candidate; accepted name was reconciled from corroborated authority records."
            )
        if reasons or conflict:
            rows.append({"plant_id": registry_row["plant_id"],
                         "common_name": registry_row["display_name"],
                         "registry_name_candidate": current, "gbif_name_candidate": match,
                         "gbif_rank": rank, "gbif_status": status,
                         "conflict_detected": conflict,
                         "status": "AUTOMATICALLY_RECONCILED" if auto_assessed else "REQUIRES_HUMAN_REVIEW",
                         "reasons": reasons})
    pairs = (("plant-camas", "plant-camassia"),)
    for first, second in pairs:
        a = next((r for r in rows if r["plant_id"] == first), None)
        b = next((r for r in rows if r["plant_id"] == second), None)
        if a and b:
            note = "Separate registry records retained. Decide whether common name/production scope is duplicate or intentional; no merge performed."
            a["reasons"].append(note)
            b["reasons"].append(note)
            a["status"] = b["status"] = "REQUIRES_HUMAN_REVIEW"
    return rows


def source_integrity(repo: Path) -> list[dict[str, Any]]:
    result = []
    for row in read_registry(repo):
        dossier = _read_dossier(repo, row)
        dossier_check = check_evidence(dossier, row, repo)
        candidate_path = repo / "research" / "candidate_records" / f"{row['plant_id']}.json"
        try:
            research_candidates = json.loads(candidate_path.read_text(encoding="utf-8")).get(
                "candidate_sources", [])
        except (OSError, ValueError):
            research_candidates = []
        for field, entries in (
            ("candidate_sources", dossier.get("candidate_sources", [])),
            ("automated_candidate_sources", research_candidates),
            ("sources", dossier.get("sources", [])),
        ):
            if not isinstance(entries, list):
                result.append({"plant_id": row["plant_id"], "record_type": field,
                               "status": "invalid_shape", "problems": ["expected list"]})
                continue
            for index, source in enumerate(entries, 1):
                if not isinstance(source, dict):
                    result.append({"plant_id": row["plant_id"], "record_type": field,
                                   "status": "invalid_record", "problems": ["not an object"]})
                    continue
                problems = []
                if field != "sources":
                    candidate_url = source.get("exact_url") or source.get("url")
                    parsed = urlparse(candidate_url) if isinstance(candidate_url, str) else None
                    if not parsed or parsed.scheme not in {"https", "http"} or not parsed.netloc:
                        problems.append("candidate exact source URL is missing or invalid")
                    for field_name in (
                        "candidate_source_id", "plant_id", "publisher", "title", "source_category",
                        "retrieval_method", "availability_status", "candidate_only_reason",
                    ):
                        if not source.get(field_name):
                            problems.append(f"candidate metadata missing {field_name}")
                    if source.get("review_status") == "human-reviewed-approved":
                        problems.append("candidate appears to claim production approval")
                    elif source.get("review_status") != "candidate_uninspected":
                        problems.append("candidate review state is not explicitly uninspected")
                    digest = source.get("source_sha256", "")
                    if digest and not re.fullmatch(r"[0-9a-f]{64}", digest):
                        problems.append("candidate source hash is malformed")
                    if (source.get("availability_status") == "retrieved_metadata_only"
                            and not re.fullmatch(r"[0-9a-f]{64}", str(digest))):
                        problems.append("retrieved candidate response has no valid hash")
                else:
                    if source.get("review_status") != "human-reviewed-approved":
                        problems.append("production source lacks approved human review")
                    if not _approved_review(source.get("review"), required_scope="source_claims"):
                        problems.append("production source lacks a complete human source-claim review")
                    parsed = urlparse(source.get("url", "")) if isinstance(source.get("url"), str) else None
                    if not parsed or parsed.scheme not in {"https", "http"} or not parsed.netloc:
                        problems.append("production source exact URL is missing or invalid")
                    for field_name in (
                        "source_id", "title", "publisher", "locator", "excerpt", "independence_key",
                    ):
                        if not source.get(field_name):
                            problems.append(f"production source missing {field_name}")
                result.append({"plant_id": row["plant_id"], "record_type": field,
                               "record_number": index, "url": source.get("url", ""),
                               "exact_url": source.get("exact_url", ""),
                               "title": source.get("title", ""),
                               "status": ("candidate" if field != "sources" and not problems else
                                          "blocked" if problems else "approved"),
                               "problems": problems})
        assessment_results = {
            item.get("source_id"): item
            for item in (dossier_check.assessment or {}).get("sources", [])
            if isinstance(item, dict)
        }
        sources = dossier.get("assessment_sources", [])
        if isinstance(sources, list):
            for index, source in enumerate(sources, 1):
                source_id = source.get("source_id", "") if isinstance(source, dict) else ""
                checked = assessment_results.get(source_id, {})
                result.append({
                    "plant_id": row["plant_id"],
                    "record_type": "assessed_source",
                    "record_number": index,
                    "url": source.get("url", "") if isinstance(source, dict) else "",
                    "exact_url": source.get("url", "") if isinstance(source, dict) else "",
                    "title": source.get("title", "") if isinstance(source, dict) else "",
                    "status": "accepted" if checked.get("accepted") else "blocked",
                    "problems": list(checked.get("problems", ["source could not be assessed"])),
                    "publisher": checked.get("publisher", ""),
                    "sha256": checked.get("sha256", ""),
                    "source_id": source_id,
                })
    return result


def reference_image_audit(repo: Path) -> list[dict[str, Any]]:
    result = []
    queue_path = repo / "plant_illustrations" / "manifests" / "reference_review_queue.json"
    try:
        queue = json.loads(queue_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        queue = []
    if isinstance(queue, list):
        for index, ref in enumerate(queue, 1):
            if not isinstance(ref, dict):
                result.append({"plant_id": "", "reference_number": index, "record_origin": "review_queue",
                               "status": "invalid_record", "problems": ["reference is not an object"]})
                continue
            problems = _image_problems(repo, ref, queued=True)
            if ref.get("verified_reference") is not True:
                problems.append("identity is not human-verified")
            if ref.get("ai_input_permitted") is not True:
                problems.append("AI-input permission not approved")
            if ref.get("review_status") != "human-reviewed-approved":
                problems.append("human identity and rights review remains pending")
            result.append({
                "plant_id": ref.get("plant_key", ""), "reference_number": index,
                "record_origin": "review_queue", "path": ref.get("path", ""),
                "original_page_url": ref.get("source_url", ""),
                "original_image_url": ref.get("download_url", ""),
                "creator": ref.get("creator", ""),
                "identified_taxon": ref.get("identified_taxon", ""),
                "identification_authority": ref.get("identification_authority", ""),
                "license": ref.get("license", ""), "license_url": ref.get("license_url", ""),
                "commercial_use": ref.get("commercial_use", "unreviewed"),
                "modifications_allowed": ref.get("modifications_allowed", "unreviewed"),
                "ai_input_basis": ref.get("ai_input_basis", "unreviewed"),
                "collection_or_observation_date": ref.get("collection_or_observation_date", ""),
                "geographic_location": ref.get("geographic_location", ""),
                "dimensions": [ref.get("width"), ref.get("height")],
                "sha256": ref.get("sha256", ""),
                "downloaded_at": ref.get("downloaded_at_utc", ""),
                "identity_reviewer": ref.get("identity_reviewer", ""),
                "identity_review_date": ref.get("identity_review_date", ""),
                "rights_reviewer": ref.get("rights_reviewer", ""),
                "rights_review_date": ref.get("rights_review_date", ""),
                "ai_input_permitted": ref.get("ai_input_permitted"),
                "verified_reference": ref.get("verified_reference"),
                "status": "approved" if not problems else "unverified",
                "problems": problems,
            })
    for row in read_registry(repo):
        dossier = _read_dossier(repo, row)
        dossier_check = check_evidence(dossier, row, repo)
        automated_image_assessment = dossier_check.assessment
        refs = dossier.get("reference_images", [])
        if not isinstance(refs, list):
            result.append({"plant_id": row["plant_id"], "reference_number": 0,
                           "status": "invalid_shape", "problems": ["reference_images is not a list"]})
            continue
        for index, ref in enumerate(refs, 1):
            if not isinstance(ref, dict):
                result.append({"plant_id": row["plant_id"], "reference_number": index,
                               "status": "invalid_record", "problems": ["reference is not an object"]})
                continue
            rights = ref.get("rights_review")
            identity = ref.get("identity_review")
            problems = []
            if automated_image_assessment is None:
                if ref.get("verified_reference") is not True:
                    problems.append("identity is not human-verified")
                if not isinstance(identity, dict) or identity.get("status") != "approved":
                    problems.append("explicit identity approval missing")
                if not isinstance(rights, dict) or rights.get("status") != "approved":
                    problems.append("explicit rights approval missing")
            if not ref.get("license_url"):
                problems.append("licence URL missing")
            if (
                ref.get("ai_input_permitted") is not True
                and not (automated_image_assessment and not automated_image_assessment.get("image_issues"))
            ):
                problems.append("AI-input permission not approved")
            if not ref.get("source_url"):
                problems.append("original source page URL missing")
            problems.extend(_image_problems(repo, ref))
            if automated_image_assessment and automated_image_assessment.get("image_issues"):
                problems.extend(automated_image_assessment["image_issues"])
            result.append({
                "plant_id": row["plant_id"], "reference_number": index,
                "record_origin": "evidence_dossier",
                "path": ref.get("path", ""), "source_url": ref.get("source_url", ""),
                "creator": ref.get("creator", ""), "identified_taxon": ref.get("identified_taxon", ""),
                "identification_authority": ref.get("identification_authority", ""),
                "original_image_url": ref.get("image_url", ""),
                "license": ref.get("license", ""), "license_url": ref.get("license_url", ""),
                "commercial_use": ref.get("commercial_use", ""),
                "modifications_allowed": ref.get("modifications_allowed", ""),
                "collection_or_observation_date": ref.get("collection_or_observation_date", ""),
                "geographic_location": ref.get("geographic_location", ""),
                "dimensions": ref.get("image_dimensions", []),
                "sha256": ref.get("sha256", ""),
                "downloaded_at": ref.get("downloaded_at", ""),
                "identity_reviewer": (identity or {}).get("reviewer", "")
                if isinstance(identity, dict) else "",
                "identity_review_date": (identity or {}).get("date", "")
                if isinstance(identity, dict) else "",
                "rights_reviewer": (rights or {}).get("reviewer", "")
                if isinstance(rights, dict) else "",
                "rights_review_date": (rights or {}).get("date", "")
                if isinstance(rights, dict) else "",
                "ai_input_permitted": ref.get("ai_input_permitted"),
                "verified_reference": ref.get("verified_reference"),
                "status": (
                    "automatically_verified" if not problems and automated_image_assessment
                    else "approved" if not problems else "unverified"
                ),
                "problems": problems,
            })
    return result


def _image_problems(repo: Path, ref: dict[str, Any], *, queued: bool = False) -> list[str]:
    problems = []
    path_value = ref.get("path")
    image_path = (repo / str(path_value)).resolve() if path_value else None
    if image_path is None or repo.resolve() not in image_path.parents or not image_path.is_file():
        return ["local image file missing or outside repository"]
    expected_hash = ref.get("sha256", "")
    if not expected_hash:
        problems.append("SHA-256 missing")
    else:
        actual_hash = sha256_file(image_path)
        if actual_hash != expected_hash:
            problems.append("SHA-256 does not match local image")
    try:
        with Image.open(image_path) as image:
            actual_dimensions = list(image.size)
            actual_format = image.format or ""
            image.verify()
    except (OSError, ValueError):
        problems.append("local image cannot be decoded")
        return problems
    dimensions = [ref.get("width"), ref.get("height")] if queued else ref.get("image_dimensions")
    if not isinstance(dimensions, list) or len(dimensions) != 2 or dimensions != actual_dimensions:
        problems.append("recorded dimensions are missing or differ from local image")
    expected_format = ref.get("format", "") if queued else ref.get("file_format", "")
    if not expected_format:
        problems.append("file format missing")
    elif str(expected_format).casefold() != actual_format.casefold():
        problems.append("recorded file format differs from local image")
    if not ref.get("downloaded_at_utc" if queued else "downloaded_at"):
        problems.append("download date missing")
    if queued and not ref.get("download_url"):
        problems.append("original image URL missing")
    return problems


def _write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
                    encoding="utf-8")


def export_reports(repo: Path) -> dict[str, Any]:
    repo = Path(repo)
    plants = audit_rows(repo)
    conflicts = taxonomy_conflicts(repo)
    integrity = source_integrity(repo)
    images = reference_image_audit(repo)
    blockers = Counter(reason for plant in plants for reason in plant["blocking_reasons"])
    report = {
        "schema_version": 1,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "plant_count": len(plants),
        "unique_plant_ids": len({plant["plant_id"] for plant in plants}),
        "processed_research_records": sum(bool(plant["last_researched_at"]) for plant in plants),
        "candidate_sources": sum(plant["candidate_source_count"] for plant in plants),
        "accepted_sources": sum(plant["accepted_source_count"] for plant in plants),
        "evidence_eligible": sum(plant["evidence_gate_status"] in {
            "eligible_for_candidate_generation", "illustration_eligible_tier_1",
            "illustration_eligible_tier_2",
        }
                                 for plant in plants),
        "tier_1": sum(plant["evidence_classification"] == "tier_1" for plant in plants),
        "tier_2": sum(plant["evidence_classification"] == "tier_2" for plant in plants),
        "tier_3": sum(plant["evidence_classification"] == "tier_3" for plant in plants),
        "legacy_review_required": sum(
            plant["evidence_classification"] == "legacy_human_review" for plant in plants
        ),
        "candidate_only": True,
        "candidate_discovery_is_candidate_only": True,
        "automated_evidence_assessment_enabled": True,
        "blocker_counts": dict(blockers.most_common()),
        "plants": plants,
    }
    _write_json(repo / "reports" / "botanical_research_campaign.json", report)
    _write_json(repo / "reports" / "BOTANICAL_TAXONOMY_CONFLICTS.json", {"records": conflicts})
    _write_json(repo / "reports" / "BOTANICAL_SOURCE_INTEGRITY.json", {"records": integrity})
    _write_json(repo / "reports" / "BOTANICAL_REFERENCE_IMAGE_AUDIT.json", {"records": images})
    lines = ["# Botanical research campaign", "",
             f"- Plant records audited: **{len(plants)}** ({report['unique_plant_ids']} unique IDs).",
             f"- Research records present: **{report['processed_research_records']}**.",
             f"- Candidate sources: **{report['candidate_sources']}**; accepted production sources: **{report['accepted_sources']}**.",
             f"- Evidence-eligible for candidate generation: **{report['evidence_eligible']}**.",
             f"- Evidence classifications: Tier 1 **{report['tier_1']}**, Tier 2 **{report['tier_2']}**, Tier 3 **{report['tier_3']}**.",
             f"- Legacy dossiers requiring the legacy review workflow: **{report['legacy_review_required']}**.",
             "", "Research discovery remains candidate-only. Tier 1/2 status reflects deterministic source, claim, conflict, and rights checks. No generated artwork is approved by evidence assessment.",
             "See `BOTANICAL_EVIDENCE_BLOCKERS.md`, `BOTANICAL_TAXONOMY_CONFLICTS.md`, and the machine-readable report."]
    (repo / "reports" / "BOTANICAL_RESEARCH_CAMPAIGN.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _write_markdown(repo / "reports" / "BOTANICAL_EVIDENCE_BLOCKERS.md", "Botanical evidence blockers",
                    [f"| {p['plant_id']} | {p['common_name']} | {', '.join(p['blocking_reasons']) or 'none'} |"
                     for p in plants],
                    "| Plant ID | Plant | Blockers |")
    _write_markdown(repo / "reports" / "BOTANICAL_TAXONOMY_CONFLICTS.md", "Botanical taxonomy review",
                    [f"| {r['plant_id']} | {r['common_name']} | {r['registry_name_candidate']} | {r['gbif_name_candidate']} | {', '.join(r['reasons'])} |"
                     for r in conflicts],
                    "| Plant ID | Plant | Registry candidate | GBIF candidate | Review required |")
    _write_markdown(repo / "reports" / "BOTANICAL_SOURCE_INTEGRITY.md", "Botanical source integrity",
                    [f"| {r['plant_id']} | {r['record_type']} | {r.get('title','')} | {r.get('status')} | {', '.join(r['problems'])} |"
                     for r in integrity],
                    "| Plant ID | Record | Title | Status | Issues |")
    _write_markdown(repo / "reports" / "BOTANICAL_REFERENCE_IMAGE_AUDIT.md",
                    "Botanical reference image audit",
                    [f"| {r['plant_id']} | {r.get('path', '')} | {r['status']} | {', '.join(r['problems'])} |"
                     for r in images],
                    "| Plant ID | Image | Status | Issues |")
    for plant in plants:
        record_path = repo / "research" / "candidate_records" / f"{plant['plant_id']}.json"
        try:
            research_record = json.loads(record_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            research_record = {}
        dossier = next(
            (item for item in read_registry(repo) if item["plant_id"] == plant["plant_id"]), {}
        )
        dossier_data = _read_dossier(repo, dossier) if dossier else {}
        source_rows = [
            *dossier_data.get("candidate_sources", []),
            *research_record.get("candidate_sources", []),
        ]
        lines = [
            f"# Plant research report: {plant['common_name']}", "",
            f"- Stable ID: `{plant['plant_id']}`",
            f"- Registry scientific-name candidate: {plant['current_scientific_name'] or 'not recorded'}",
            f"- Accepted name: {plant['accepted_name'] or 'not adjudicated'}",
            f"- Taxonomic authority: {plant['taxonomic_authority'] or 'not adjudicated'}",
            f"- Research status: {research_record.get('research_status', 'not yet researched')}",
            f"- Evidence classification: {plant['evidence_classification']} "
            f"(confidence {plant['evidence_confidence'] or 'not assessed'}, completeness {plant['evidence_completeness'] or 'not assessed'})",
            f"- Eligible for publication: {plant['publication_eligible']}; illustration: {plant['illustration_eligible']}",
            f"- Last research run: {plant['last_researched_at'] or 'not recorded'}",
            "- Automated assessment validates recorded provenance and claim citations; it does not independently prove botanical interpretation.",
            "", "## Taxonomy and adjudication", "",
            f"- Taxonomy status: {plant['taxonomy_status']}",
            f"- Authority candidate results: {json.dumps(research_record.get('providers', {}), ensure_ascii=False, sort_keys=True)}",
            "- POWO, WFO and specialist regional authorities require manual review unless an explicit provider result is recorded.",
            "", "## Morphology", "",
            f"- Recorded trait coverage: {plant['morphological_trait_coverage']}",
            "- Trait presence is not proof of claim support; verify each trait against inspected sources.",
            "", "## Candidate sources", "",
            "| Candidate ID | Publisher | Title | URL | Status |",
            "|---|---|---|---|---|",
        ]
        for source in source_rows:
            if isinstance(source, dict):
                url = source.get("exact_url") or source.get("url") or ""
                title = str(source.get("title", "")).replace("|", "\\|")
                publisher = str(source.get("publisher", "")).replace("|", "\\|")
                status = str(source.get("review_status") or "uninspected").replace("|", "\\|")
                lines.append(
                    f"| {source.get('candidate_source_id', '')} | {publisher} | {title} | "
                    f"{url} | candidate / {status} |"
                )
        if not source_rows:
            lines.append("| — | — | No candidate source recorded | — | manual research required |")
        lines.extend(["", "## Blocking reasons", ""])
        lines.extend(f"- {reason}" for reason in plant["blocking_reasons"])
        if not plant["blocking_reasons"]:
            lines.append("- None reported by the current evidence gate.")
        lines.extend(["", "## Human action", "",
                      "Resolve only entries in the targeted review queue. Unsupported details are excluded from illustration prompts. "
                      "Candidate-discovery records are not production evidence; do not copy them into assessed sources without "
                      "an exact-source snapshot, claim locator, and supporting excerpt. Human visual, art-direction, and "
                      "publication-rights review remains mandatory for artwork."])
        report_path = repo / "research" / "plant_reports" / f"{plant['plant_id']}.md"
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


def _write_markdown(path: Path, title: str, rows: list[str], header: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"# {title}\n\n{header}\n|---|---|---|---|\n" +
                    ("\n".join(rows) if rows else "| — | — | — | — |") + "\n",
                    encoding="utf-8")
