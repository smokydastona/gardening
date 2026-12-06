"""Inspect an exact GBIF taxon record without promoting a search result to evidence."""

from __future__ import annotations

import hashlib
import json
import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from itertools import combinations
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

from PIL import Image, UnidentifiedImageError

from gardening.research.client import ResearchClient

GBIF_BACKBONE = "d7dddbf4-2cf0-4f39-9b2a-bb099caae36c"
POLICY_VERSION = "risk-evidence-v2"
SEARCH_PATH = re.compile(r"(?:^|/)(?:search|match|autocomplete)(?:/|$)", re.I)
TAXON_CLAIMS = (
    "accepted_name", "taxonomic_authorship", "taxonomic_family",
    "taxonomic_rank", "taxonomic_status",
)
MORPHOLOGY_CLAIMS = (
    "growth_habit", "mature_height", "mature_spread", "root_or_storage_structure",
    "stem_characteristics", "leaf_arrangement", "leaf_morphology", "leaf_margins",
    "leaf_venation", "leaf_texture", "flower_structure", "inflorescence", "flower_colour",
    "flowering_period", "fruit_or_seed_structure", "seed_characteristics",
    "diagnostic_features", "seasonal_changes",
)
CRITICAL_CLAIMS = ("growth_habit", "leaf_arrangement", "leaf_morphology", "diagnostic_features")
RISK_CLAIMS = ("safety", "ecology")
ALLOWED_RANKS = {"SPECIES", "SUBSPECIES", "VARIETY", "FORM", "CULTIVAR", "HYBRID"}
AUTHORITY_HOSTS = {
    "api.gbif.org": ("GBIF", "gbif", frozenset({"taxonomy"})),
    "www.itis.gov": ("ITIS", "itis", frozenset({"taxonomy"})),
    "powo.science.kew.org": ("Kew POWO", "kew", frozenset({"taxonomy", "morphology"})),
    "www.worldfloraonline.org": ("World Flora Online", "wfo", frozenset({"taxonomy"})),
    "linnet.geog.ubc.ca": ("E-Flora BC", "ubc", frozenset({"taxonomy", "morphology", "ecology"})),
    "burkeherbarium.org": ("Burke Herbarium", "burke", frozenset({"taxonomy", "morphology", "ecology"})),
    "plants.usda.gov": ("USDA PLANTS", "usda", frozenset({"taxonomy", "morphology"})),
    "a100.gov.bc.ca": ("BC Species and Ecosystems Explorer", "bcgov", frozenset({"ecology", "safety"})),
    "efloras.org": ("eFloras", "efloras", frozenset({"taxonomy", "morphology"})),
    "www.efloras.org": ("eFloras", "efloras", frozenset({"taxonomy", "morphology"})),
    "floranorthamerica.org": ("Flora of North America", "fna", frozenset({"taxonomy", "morphology"})),
    "www.floranorthamerica.org": ("Flora of North America", "fna", frozenset({"taxonomy", "morphology"})),
    "extension.oregonstate.edu": ("Oregon State Extension", "osu", frozenset({"morphology", "safety"})),
    "extension.wsu.edu": ("Washington State Extension", "wsu", frozenset({"morphology", "safety"})),
    "gardening.cornell.edu": ("Cornell Gardening", "cornell", frozenset({"morphology", "safety"})),
    "extension.umn.edu": ("University of Minnesota Extension", "umn", frozenset({"morphology", "safety"})),
    "www.rhs.org.uk": ("Royal Horticultural Society", "rhs", frozenset({"taxonomy", "morphology", "safety"})),
}


@dataclass
class DossierAssessment:
    classification: str = "tier_3"
    confidence: str = "insufficient"
    completeness: float = 0.0
    publication_eligible: bool = False
    illustration_eligible: bool = False
    supported_claims: dict[str, str] = field(default_factory=dict)
    claim_corroboration: dict[str, dict[str, Any]] = field(default_factory=dict)
    trait_status: dict[str, str] = field(default_factory=dict)
    sources: list[dict[str, Any]] = field(default_factory=list)
    image_issues: list[str] = field(default_factory=list)
    blockers: list[str] = field(default_factory=list)
    review_queue: list[dict[str, str]] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "policy_version": POLICY_VERSION,
            "classification": self.classification,
            "confidence": self.confidence,
            "completeness": self.completeness,
            "publication_eligible": self.publication_eligible,
            "illustration_eligible": self.illustration_eligible,
            "supported_claims": self.supported_claims,
            "claim_corroboration": self.claim_corroboration,
            "trait_status": self.trait_status,
            "sources": self.sources,
            "image_issues": self.image_issues,
            "blockers": self.blockers,
            "review_queue": self.review_queue,
        }


def _iso_date(value: object) -> bool:
    try:
        return (
            isinstance(value, str)
            and re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) is not None
            and date.fromisoformat(value) <= date.today()
        )
    except ValueError:
        return False


def _json_pointer(value: object, pointer: object) -> object:
    if not isinstance(pointer, str) or not pointer.startswith("/"):
        return None
    for part in pointer[1:].split("/"):
        if "~" in part:
            return None
        if isinstance(value, dict):
            value = value.get(part)
        elif isinstance(value, list) and part.isdecimal() and int(part) < len(value):
            value = value[int(part)]
        else:
            return None
    return value


def _lineage_identifier(value: str) -> str:
    value = value.strip().casefold()
    candidate = value
    doi_url = re.fullmatch(r"https?://(?:dx\.)?doi\.org/([^?#]+)", value)
    if doi_url:
        candidate = unquote(doi_url.group(1)).casefold()
    elif value.startswith("doi:"):
        candidate = value[4:].strip()
    return candidate if re.fullmatch(r"10\.\d{4,9}/\S+", candidate) else value


def _independence_metadata(source: dict) -> dict[str, Any]:
    def meaningful(value: object) -> bool:
        return (
            isinstance(value, str)
            and bool(value.strip())
            and value.strip().casefold() not in {
                "unknown", "unverified", "pending", "none", "n/a", "not assessed"
            }
        )

    group = source.get("independent_source_group")
    lineage = source.get("source_lineage")
    assessment = source.get("independence_assessment")
    if not (
        meaningful(group)
        and meaningful(assessment)
        and isinstance(lineage, list)
        and lineage
        and all(meaningful(item) for item in lineage)
    ):
        return {}
    return {
        "independent_source_group": group.strip().casefold(),
        "source_lineage": sorted({_lineage_identifier(item) for item in lineage}),
        "independence_assessment": assessment.strip(),
    }


def _has_independent_pair(sources: list[dict[str, Any]]) -> bool:
    for first, second in combinations(sources, 2):
        if not first.get("source_lineage") or not second.get("source_lineage"):
            continue
        if (
            first["independence_key"] != second["independence_key"]
            and first["independent_source_group"] != second["independent_source_group"]
            and first["publication_id"] != second["publication_id"]
            and first["sha256"] != second["sha256"]
            and set(first["source_lineage"]).isdisjoint(second["source_lineage"])
            and first["publication_id"] not in second["source_lineage"]
            and second["publication_id"] not in first["source_lineage"]
        ):
            return True
    return False


def _assessment_source(repo: Path, source: object, accepted_name: str) -> tuple[dict, dict | None]:
    result: dict[str, Any] = {"source_id": "", "accepted": False, "problems": []}
    problems = result["problems"]
    if not isinstance(source, dict):
        problems.append("source metadata is not an object")
        return result, None
    source_id = source.get("source_id")
    result["source_id"] = source_id if isinstance(source_id, str) else ""
    for key in ("source_id", "title", "url", "snapshot_path", "sha256", "accessed_at",
                "publication_id", "retrieval_method", "content_type"):
        if not isinstance(source.get(key), str) or not source[key].strip():
            problems.append(f"missing source {key}")
    url = source.get("url", "")
    parsed = urlsplit(url if isinstance(url, str) else "")
    host_info = AUTHORITY_HOSTS.get((parsed.hostname or "").lower())
    if parsed.scheme != "https" or parsed.username or parsed.password or host_info is None:
        problems.append("source URL is not an approved authoritative HTTPS host")
    if SEARCH_PATH.search(parsed.path) or any(
        key.casefold() in {"q", "query", "search", "name", "srchkey"}
        for key, _ in parse_qsl(parsed.query)
    ):
        problems.append("search and name-match URLs are discovery, not inspected records")
    if not _iso_date(source.get("accessed_at")):
        problems.append("invalid source access date")
    if source.get("http_status") != 200 or source.get("retrieval_method") != "official_institution_record":
        problems.append("official source retrieval is not established")
    if host_info:
        result.update(publisher=host_info[0], independence_key=host_info[1],
                      scopes=sorted(host_info[2]), host=parsed.hostname)
        declared = source.get("publisher")
        if declared != host_info[0]:
            problems.append("declared publisher does not match the source host")
    snapshot_value = source.get("snapshot_path", "")
    snapshot = (repo / snapshot_value).resolve() if isinstance(snapshot_value, str) else repo
    if repo.resolve() not in snapshot.parents or not snapshot.is_file():
        problems.append("source snapshot is missing or outside the repository")
        return result, None
    try:
        raw = snapshot.read_bytes()
        if hashlib.sha256(raw).hexdigest() != source.get("sha256"):
            problems.append("source snapshot SHA-256 mismatch")
        if source.get("final_url") != url:
            problems.append("final URL does not match exact source URL")
    except OSError:
        problems.append("source snapshot cannot be read")
        return result, None
    adapter = source.get("adapter")
    if adapter == "gbif_taxon_v1":
        try:
            payload = json.loads(raw)
        except (UnicodeDecodeError, json.JSONDecodeError):
            problems.append("GBIF taxon snapshot is not valid JSON")
            return result, None
        record = _json_pointer(payload, source.get("record_locator"))
        if not isinstance(record, dict):
            problems.append("record locator does not identify a JSON record")
            return result, None
        if not host_info or host_info[1] != "gbif" or record.get("datasetKey") != GBIF_BACKBONE:
            problems.append("GBIF record is not a GBIF backbone taxon record")
            return result, None
        mapped = {
            "accepted_name": record.get("canonicalName"),
            "taxonomic_authorship": record.get("authorship"),
            "taxonomic_family": record.get("family"),
            "taxonomic_rank": record.get("rank"),
            "taxonomic_status": record.get("taxonomicStatus"),
        }
        record = {"taxon": mapped, "claims": {}}
        result["adapter"] = adapter
    elif adapter == "quoted_evidence_v1":
        if not host_info or host_info[1] in {"gbif", "itis"}:
            problems.append("quoted evidence adapter is not allowed for this publisher")
            return result, None
        try:
            raw_text = raw.decode("utf-8")
        except UnicodeDecodeError:
            problems.append("source snapshot is not UTF-8 text")
            return result, None
        locator = source.get("record_locator")
        if not isinstance(locator, str) or not locator.strip() or locator not in raw_text:
            problems.append("source record locator is absent from the captured source")
            return result, None
        record = {"_raw_text": raw_text}
        result["adapter"] = adapter
    else:
        problems.append("source adapter is unsupported")
        return result, None
    if adapter == "gbif_taxon_v1" and record.get("taxon", {}).get("accepted_name") != accepted_name:
        problems.append("source record does not identify the exact accepted taxon")
    if adapter == "quoted_evidence_v1" and accepted_name not in record["_raw_text"]:
        problems.append("quoted source does not identify the exact accepted taxon")
    result["publication_id"] = _lineage_identifier(str(source.get("publication_id", "")))
    result["sha256"] = source.get("sha256", "")
    result["url"] = url
    result.update(_independence_metadata(source))
    result["accepted"] = not problems
    return result, record if not problems else None


def assess_dossier(evidence: dict, repo: Path) -> DossierAssessment:
    """Assess explicit claim citations and image provenance using conservative rules."""
    out = DossierAssessment()
    sources_raw = evidence.get("assessment_sources", [])
    if not isinstance(sources_raw, list):
        sources_raw = []
        out.blockers.append("assessment_sources must be a list")
    accepted_name = evidence.get("accepted_name")
    records: dict[str, tuple[dict, dict]] = {}
    id_counts = Counter(
        source.get("source_id")
        for source in sources_raw if isinstance(source, dict) and isinstance(source.get("source_id"), str)
    )
    seen: set[str] = set()
    for source in sources_raw:
        checked, record = _assessment_source(repo, source, accepted_name or "")
        source_id = checked["source_id"]
        if not source_id or source_id in seen or id_counts[source_id] > 1:
            checked["accepted"] = False
            checked["problems"].append("source ID is blank or duplicated")
        seen.add(source_id)
        out.sources.append(checked)
        if checked["accepted"] and record is not None:
            records[source_id] = (checked, record)

    claims = evidence.get("assessment_claims", {})
    if not isinstance(claims, dict):
        claims = {}
        out.blockers.append("assessment_claims must be an object")
    support: dict[str, list[dict[str, Any]]] = {}
    allowed = {*TAXON_CLAIMS, *MORPHOLOGY_CLAIMS, *RISK_CLAIMS}
    for claim, assertion in claims.items():
        if claim not in allowed or not isinstance(assertion, dict):
            out.blockers.append(f"unknown or malformed claim: {claim}")
            continue
        value = assertion.get("value")
        citations = assertion.get("citations")
        if not isinstance(value, str) or not value.strip() or not isinstance(citations, list):
            continue
        if (
            re.fullmatch(r"(?:unknown|unresolved|not assessed|unavailable|pending|tbd|n/?a)",
                         value.strip(), re.I)
            and not (claim in MORPHOLOGY_CLAIMS and value.strip().casefold() == "not applicable")
        ):
            continue
        valid_support: list[dict[str, Any]] = []
        observed_values = set()
        for citation in citations:
            if not isinstance(citation, dict) or citation.get("source_id") not in records:
                continue
            source_info, record = records[citation["source_id"]]
            scopes = source_info["scopes"]
            claim_scope = (
                "taxonomy" if claim in TAXON_CLAIMS else
                "ecology" if claim == "ecology" else
                "safety" if claim == "safety" else "morphology"
            )
            if claim_scope not in scopes:
                continue
            if source_info.get("adapter") == "quoted_evidence_v1":
                excerpt = citation.get("excerpt")
                observed = citation.get("observed_value")
                locator = citation.get("locator")
                raw_text = record.get("_raw_text", "")
                if (
                    not isinstance(excerpt, str) or not excerpt.strip()
                    or not isinstance(observed, str) or not observed.strip()
                    or not isinstance(locator, str) or not locator.strip()
                    or excerpt not in raw_text or locator not in raw_text
                    or observed not in excerpt
                ):
                    continue
            elif claim in TAXON_CLAIMS:
                expected_locator = f"/taxon/{claim}"
                observed = record.get("taxon", {}).get(claim)
                locator = citation.get("locator")
            else:
                expected_locator = f"/claims/{claim}/value"
                observed = _json_pointer(record, expected_locator)
                locator = citation.get("locator")
            if (
                source_info.get("adapter") != "quoted_evidence_v1"
                and (locator != expected_locator or not isinstance(observed, str))
            ):
                continue
            observed_values.add(observed)
            if observed == value:
                valid_support.append(source_info)
        if len(observed_values) > 1:
            out.blockers.append(f"contradictory authoritative records for {claim}")
        if assertion.get("conflicting_evidence") is True:
            out.blockers.append(f"unresolved material conflict for {claim}")
        if valid_support:
            out.supported_claims[claim] = value
            support[claim] = valid_support

    for claim in TAXON_CLAIMS:
        if claim not in out.supported_claims:
            out.blockers.append(f"taxonomic claim {claim} lacks authoritative support")
    rank = str(out.supported_claims.get("taxonomic_rank", "")).upper()
    if rank not in ALLOWED_RANKS:
        out.blockers.append("taxonomic concept is not resolved to species, cultivar, or hybrid scope")
    if str(out.supported_claims.get("taxonomic_status", "")).upper() not in {"ACCEPTED", "CULTIVAR", "HYBRID"}:
        out.blockers.append("taxonomic status is not accepted")

    applicability = evidence.get("trait_applicability", {})
    if not isinstance(applicability, dict):
        applicability = {}
        out.blockers.append("trait_applicability must be an object")
    for trait in MORPHOLOGY_CLAIMS:
        status = applicability.get(trait, "unknown")
        if status not in {"documented", "unsupported", "not_applicable", "unknown", "conflicting"}:
            out.blockers.append(f"invalid applicability status for {trait}")
            status = "unknown"
        if status == "conflicting":
            out.trait_status[trait] = "conflicting"
            out.blockers.append(f"unresolved conflicting applicability for {trait}")
        elif status == "not_applicable":
            if out.supported_claims.get(trait) == "not applicable":
                out.trait_status[trait] = "not_applicable"
            else:
                out.trait_status[trait] = "unsupported"
                out.blockers.append(f"inapplicable status for {trait} lacks source support")
        elif out.supported_claims.get(trait) == "not applicable":
            out.trait_status[trait] = "unsupported"
            out.blockers.append(f"not-applicable claim for {trait} lacks applicability status")
        elif trait in out.supported_claims:
            out.trait_status[trait] = "documented"
        else:
            out.trait_status[trait] = "unknown" if status == "unknown" else "unsupported"
    out.completeness = round(
        sum(status in {"documented", "not_applicable"} for status in out.trait_status.values())
        / len(MORPHOLOGY_CLAIMS),
        3,
    )
    for claim in CRITICAL_CLAIMS:
        if out.trait_status.get(claim) != "documented":
            out.blockers.append(f"critical illustration claim {claim} is unsupported")
    for risk in RISK_CLAIMS:
        if risk not in out.supported_claims:
            out.blockers.append(f"{risk} risk assessment is unresolved")

    for claim in out.supported_claims:
        supporting_sources = support.get(claim, [])
        corroborated = _has_independent_pair(supporting_sources)
        out.claim_corroboration[claim] = {
            "supporting_source_ids": sorted({source["source_id"] for source in supporting_sources}),
            "documented_independent_pair": corroborated,
        }
        if not corroborated:
            out.blockers.append(
                f"claim {claim} lacks documented independent corroboration"
            )

    image_issues, _ = _assessed_references(evidence, repo, accepted_name)
    out.image_issues = image_issues
    if not out.blockers:
        out.publication_eligible = True
        complete = all(status in {"documented", "not_applicable"} for status in out.trait_status.values())
        unresolved_image_identity_or_rights = any(
            any(term in issue.casefold() for term in (
                "creator", "licence", "license", "ai-input", "identity", "taxon does not match",
                "historical artwork", "hash mismatch", "unreadable image",
            ))
            for issue in image_issues
        )
        if unresolved_image_identity_or_rights:
            out.publication_eligible = False
            out.classification, out.confidence = "tier_3", "insufficient"
        elif complete and not image_issues:
            out.classification, out.confidence = "tier_1", "strong"
            out.illustration_eligible = True
        else:
            out.classification, out.confidence = "tier_2", "adequate"
            # Unsupported details are excluded from the generated prompt; core claims
            # and cleared reference identity/rights are mandatory for illustration.
            out.illustration_eligible = not image_issues
    out.review_queue = [
        {"decision": problem, "why": "Automated sources conflict or do not establish this material fact."}
        for problem in [
            *out.blockers,
            *[issue for issue in image_issues if any(
                term in issue.casefold() for term in (
                    "creator", "licence", "license", "ai-input", "identity", "taxon does not match",
                    "historical artwork", "hash mismatch", "unreadable image",
                )
            )],
        ]
    ]
    return out


def _assessed_references(
    evidence: dict, repo: Path, accepted_name: object
) -> tuple[list[str], list[Path]]:
    from gardening.illustrations.evidence import CLOSE_UP_VIEWS, VIEWS, _approved_review, _http

    issues: list[str] = []
    usable: list[Path] = []
    views: set[str] = set()
    digests: set[str] = set()
    refs = evidence.get("reference_images", [])
    if not isinstance(refs, list):
        return ["reference_images must be a list"], []
    for ref in refs:
        issue_count = len(issues)
        if not isinstance(ref, dict):
            issues.append("reference image metadata is not an object")
            continue
        path_value = ref.get("path")
        path = (repo / path_value).resolve() if isinstance(path_value, str) else repo
        if repo.resolve() not in path.parents or not path.is_file():
            issues.append("reference image is missing or outside the repository")
            continue
        if any("historical" in part.casefold() for part in path.parts) or "historical" in str(ref.get("source_category", "")).casefold():
            issues.append(f"{path_value}: historical artwork cannot be botanical evidence")
            continue
        for key in ("creator", "identified_taxon", "license", "license_url", "rights_basis"):
            if not isinstance(ref.get(key), str) or not ref[key].strip():
                issues.append(f"{path_value}: missing {key}")
        for key in ("source_url", "image_url"):
            if not _http(ref.get(key)):
                issues.append(f"{path_value}: invalid {key}")
        if ref.get("identified_taxon") != accepted_name:
            issues.append(f"{path_value}: reference taxon does not match the assessed taxon")
        license_terms = _license_terms(ref.get("license"), ref.get("license_url"))
        if license_terms is None:
            issues.append(f"{path_value}: licence identity cannot be verified automatically")
        else:
            commercial, modifications = license_terms
            if (ref.get("commercial_use") == "permitted") != commercial:
                issues.append(f"{path_value}: recorded commercial-use permission conflicts with licence")
            if (ref.get("modifications_allowed") == "permitted") != modifications:
                issues.append(f"{path_value}: recorded modification permission conflicts with licence")
        if ref.get("ai_input_permitted") is not True:
            issues.append(f"{path_value}: AI-input permission is not established")
        if ref.get("view") not in VIEWS:
            issues.append(f"{path_value}: invalid reference view")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != ref.get("sha256") or digest in digests:
            issues.append(f"{path_value}: image hash mismatch or duplicate image")
        try:
            with Image.open(path) as image:
                if list(image.size) != ref.get("image_dimensions") or image.format != ref.get("file_format"):
                    issues.append(f"{path_value}: dimensions or image format mismatch")
                image.verify()
        except (OSError, ValueError, UnidentifiedImageError):
            issues.append(f"{path_value}: unreadable image")
        rights_ok = _cc0_reference(ref, repo, accepted_name)
        if not rights_ok and (
            ref.get("ai_input_permitted") is not True
            or ref.get("commercial_use") != "permitted"
            or ref.get("modifications_allowed") != "permitted"
            or not _approved_review(ref.get("rights_review"), required_scope="image_rights")
            or not _approved_review(ref.get("identity_review"), required_scope="image_identity")
        ):
            issues.append(f"{path_value}: image identity, licence, or AI-input rights need review")
        if len(issues) == issue_count:
            usable.append(path)
        if isinstance(ref.get("view"), str):
            views.add(ref["view"])
        digests.add(digest)
    if len(digests) < 2:
        issues.append("fewer than two distinct images are available")
    if "whole plant" not in views:
        issues.append("whole-plant reference image is missing")
    if not views.intersection(CLOSE_UP_VIEWS):
        issues.append("diagnostic close-up reference image is missing")
    return issues, usable


def _cc0_reference(ref: dict, repo: Path, accepted_name: object) -> bool:
    """Accept only a hash-bound iNaturalist research observation with CC0 photo metadata."""
    snapshot_value = ref.get("identity_snapshot_path")
    snapshot_hash = ref.get("identity_snapshot_sha256")
    if not isinstance(snapshot_value, str) or not isinstance(snapshot_hash, str):
        return False
    snapshot = (repo / snapshot_value).resolve()
    if repo.resolve() not in snapshot.parents or not snapshot.is_file():
        return False
    try:
        raw = snapshot.read_bytes()
        if hashlib.sha256(raw).hexdigest() != snapshot_hash:
            return False
        payload = json.loads(raw)
    except (OSError, ValueError):
        return False
    results = payload.get("results") if isinstance(payload, dict) else None
    if not isinstance(results, list) or len(results) != 1 or not isinstance(results[0], dict):
        return False
    observation = results[0]
    taxon = observation.get("taxon")
    if not isinstance(taxon, dict):
        return False
    observation_id = observation.get("id")
    source_url = f"https://www.inaturalist.org/observations/{observation_id}"
    if (
        observation.get("quality_grade") != "research"
        or taxon.get("name") != accepted_name
        or taxon.get("rank") not in {"species", "subspecies", "variety"}
        or ref.get("source_url") != source_url
        or ref.get("license") not in {"CC0", "CC0 1.0"}
        or ref.get("license_url") != "https://creativecommons.org/publicdomain/zero/1.0/"
    ):
        return False
    identifiers = {
        item.get("user", {}).get("id")
        for item in observation.get("identifications", [])
        if isinstance(item, dict) and item.get("current") is True
        and isinstance(item.get("taxon"), dict)
        and item["taxon"].get("id") == taxon.get("id")
        and isinstance(item.get("user"), dict) and item["user"].get("id")
    }
    photo_id = ref.get("provider_photo_id")
    photos = observation.get("photos", [])
    user = observation.get("user") or {}
    return (
        len(identifiers) >= 2
        and isinstance(user, dict)
        and ref.get("creator") in {user.get("name"), user.get("login")}
        and any(
            isinstance(photo, dict) and photo.get("id") == photo_id
            and photo.get("license_code") == "cc0"
            and ref.get("image_url") in {photo.get("url"), photo.get("original_url")}
            for photo in photos
        )
    )


def _license_terms(license_name: object, license_url: object) -> tuple[bool, bool] | None:
    if not isinstance(license_name, str) or not isinstance(license_url, str):
        return None
    normalized = re.sub(r"\s+", " ", license_name.strip().upper())
    if normalized in {"CC0", "CC0 1.0"}:
        expected = "https://creativecommons.org/publicdomain/zero/1.0/"
        return (True, True) if license_url == expected else None
    match = re.fullmatch(r"CC BY(-SA|-NC|-ND)? (2\.0|2\.5|3\.0|4\.0)", normalized)
    if not match:
        return None
    variation, version = match.groups()
    code = "by" + (variation or "").lower()
    expected_prefix = f"https://creativecommons.org/licenses/{code}/{version}/"
    if license_url.rstrip("/") != expected_prefix.rstrip("/"):
        return None
    return variation != "-NC", variation != "-ND"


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
    for record_field in ("scientificName", "authorship", "family"):
        if not isinstance(record.get(record_field), str) or not record[record_field].strip():
            problems.append(f"record does not provide {record_field}")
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
