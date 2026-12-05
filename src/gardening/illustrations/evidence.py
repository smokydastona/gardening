"""Botanical evidence records that gate illustration generation.

Schema-v1 dossiers use deterministic, claim-level evidence and rights assessment; legacy
records retain the named-human review gate. Either route authorizes candidates only and never
approves generated artwork.
"""

from __future__ import annotations

import csv
import json
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from gardening.illustrations.publication_gate import keyify, sha256_file, sha256_json

REQUIRED_TRAITS = (
    "growth_habit",
    "mature_height",
    "mature_spread",
    "root_or_storage_structure",
    "stem_characteristics",
    "leaf_arrangement",
    "leaf_morphology",
    "leaf_margins",
    "leaf_venation",
    "leaf_texture",
    "flower_structure",
    "inflorescence",
    "flower_colour",
    "flowering_period",
    "fruit_or_seed_structure",
    "seed_characteristics",
    "diagnostic_features",
    "seasonal_changes",
)
OPTIONAL_TRAITS = ("known_variation_or_uncertainty",)
VIEWS = (
    "whole plant",
    "leaf close-up",
    "flower close-up",
    "stem or branching",
    "fruit or seed",
    "root",
    "diagnostic close-up",
)
CLOSE_UP_VIEWS = {
    "leaf close-up", "flower close-up", "stem or branching", "fruit or seed",
    "root", "diagnostic close-up",
}
AUTOMATION_IDENTITY = re.compile(
    r"\b(bot|copilot|github[- ]actions|automation|automated|agent|gpt|claude|gemini|"
    r"chatgpt|system|service account)\b",
    re.IGNORECASE,
)
PLACEHOLDER = re.compile(
    r"^(?:n/?a|none|unknown|tbd|todo|placeholder|candidate|unverified|not reviewed|pending)$",
    re.IGNORECASE,
)
DISCOVERY_ONLY_SOURCE = re.compile(
    r"search[- _]?(?:engine[- _]?)?result|search[- _]discovery|"
    r"api[- _]discovery|metadata[- _]only|snippet",
    re.IGNORECASE,
)

CATEGORY_TEMPLATES = {
    ("vegetable", ""): "vegetable",
    ("herb", ""): "herb",
    ("fruit", ""): "fruit",
    ("flower", "annual"): "annual",
    ("flower", "perennial"): "perennial",
    ("flower", "bulb"): "bulb",
    ("shrub-tree", ""): "woody",
    ("native", ""): "native",
    ("vine", ""): "climber",
    ("ornamental", ""): "ornamental",
    ("perennial-edible", ""): "perennial",
}


def template_for(category: str, subcategory: str, evidence: dict | None = None) -> str:
    """Registry category picks the template; documented habit refines woody/ornamental plants.

    Refinement uses only the human-verified evidence text (never a guess): a woody plant whose
    verified habit says "tree" gets the tree template, otherwise the shrub template; ferns and
    grasses are recognised from the accepted name, display name or verified habit.
    """
    base = CATEGORY_TEMPLATES.get((category, subcategory)) or CATEGORY_TEMPLATES.get(
        (category, ""), "ornamental"
    )
    if not isinstance(evidence, dict):
        return base
    traits = (
        evidence.get("diagnostic_traits")
        if isinstance(evidence.get("diagnostic_traits"), dict)
        else {}
    )
    text = " ".join(
        str(v)
        for v in (
            evidence.get("display_name"),
            evidence.get("accepted_name"),
            traits.get("growth_habit"),
        )
    ).lower()
    words = set(text.replace(",", " ").replace(";", " ").replace("-", " ").split())
    if base in ("ornamental", "native", "perennial") and ("fern" in text or "ferns" in words):
        return "fern"
    if base in ("ornamental", "native", "perennial") and ("grass" in words or "grasses" in words):
        return "grass"
    if base == "woody":
        return "tree" if "tree" in words else "shrub"
    return base


@dataclass
class EvidenceCheck:
    plant_id: str
    key: str
    problems: list[str] = field(default_factory=list)
    evidence: dict | None = None
    reference_paths: list[Path] = field(default_factory=list)
    assessment: dict | None = None

    @property
    def eligible(self) -> bool:
        return not self.problems

    @property
    def prompt_evidence(self) -> dict | None:
        if not isinstance(self.evidence, dict) or not isinstance(self.assessment, dict):
            return self.evidence
        supported = self.assessment.get("supported_claims", {})
        traits = self.evidence.get("diagnostic_traits", {})
        if not isinstance(supported, dict) or not isinstance(traits, dict):
            return self.evidence
        output = dict(self.evidence)
        output["diagnostic_traits"] = {
            name: value
            if name in supported and supported[name] == value and value != "not applicable"
            else ""
            for name, value in traits.items()
        }
        return output


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip()) and not PLACEHOLDER.fullmatch(value.strip())


def _http(value: object) -> bool:
    if not _text(value):
        return False
    parsed = urlparse(str(value))
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


def _reviewer(value: object) -> bool:
    return _text(value) and len(str(value).split()) >= 2 and not AUTOMATION_IDENTITY.search(str(value))


def _iso_date(value: object) -> bool:
    if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        return False
    try:
        return date.fromisoformat(str(value)) <= date.today()
    except ValueError:
        return False


def _approved_review(value: object, *, required_scope: str = "") -> bool:
    if not isinstance(value, dict):
        return False
    scope = value.get("scope")
    return (
        value.get("status") == "approved"
        and _reviewer(value.get("reviewer"))
        and _iso_date(value.get("date"))
        and _text(value.get("notes"))
        and (not required_scope or scope == required_scope)
    )


def check_evidence(evidence: object, row: dict[str, str], repo: Path) -> EvidenceCheck:
    key = keyify(row["display_name"])
    result = EvidenceCheck(row["plant_id"], key)
    problems = result.problems
    if not isinstance(evidence, dict):
        problems.append("evidence is not a JSON object")
        return result
    result.evidence = evidence
    if evidence.get("plant_key") != key or evidence.get("display_name") != row["display_name"]:
        problems.append("plant_key/display_name do not match the registry")
    if "assessment_schema_version" in evidence:
        if type(evidence.get("assessment_schema_version")) is not int or evidence.get(
            "assessment_schema_version"
        ) != 1:
            problems.append("unsupported automated assessment schema version")
            return result
        from gardening.research.assessment import assess_dossier

        assessment = assess_dossier(evidence, repo)
        result.assessment = assessment.as_dict()
        evidence = {**evidence, "_assessment": result.assessment}
        result.evidence = evidence
        result.reference_paths = _validated_assessment_reference_paths(evidence, repo)
        if not assessment.illustration_eligible:
            problems.extend(assessment.blockers)
            problems.extend(assessment.image_issues)
            if not problems:
                problems.append(
                    f"{assessment.classification} evidence does not authorize illustration"
                )
        return result
    if evidence.get("taxon_verified") is not True:
        problems.append("taxon not verified by a human")
    for name in (
        "accepted_name", "taxonomic_authority", "taxonomic_rank", "taxonomic_status",
        "taxonomic_authorship", "taxonomic_family", "taxonomic_genus", "taxonomic_species",
    ):
        if not _text(evidence.get(name)):
            problems.append(f"{name} missing")
    allowed_ranks = {"SPECIES", "SUBSPECIES", "VARIETY", "CULTIVAR", "HYBRID"}
    rank = str(evidence.get("taxonomic_rank", "")).upper()
    if rank and rank not in allowed_ranks:
        problems.append(f"taxonomic rank {rank!r} is not a resolved species-or-below concept")
    if evidence.get("taxonomic_status") and str(evidence["taxonomic_status"]).upper() not in {
        "ACCEPTED", "CULTIVAR", "HYBRID"
    }:
        problems.append("taxonomic status is not recorded as accepted")
    if not _http(evidence.get("taxonomic_record_url")):
        problems.append("taxonomic authority record URL missing")
    if not _iso_date(evidence.get("taxonomic_accessed_at")):
        problems.append("taxonomic authority access date missing or invalid")
    synonyms = evidence.get("taxonomic_synonyms")
    if not isinstance(synonyms, list) or any(not _text(item) for item in synonyms):
        problems.append("taxonomic_synonyms must be a reviewed list (empty when none are documented)")
    if not _text(evidence.get("taxonomy_conflict_resolution")):
        problems.append("taxonomy conflict review or explicit no-conflict statement missing")
    human = evidence.get("human_verification")
    if not _approved_review(human, required_scope="taxonomy_and_morphology"):
        problems.append("explicit named-human taxonomy_and_morphology approval is incomplete or invalid")
    traits = evidence.get("diagnostic_traits")
    if not isinstance(traits, dict):
        problems.append("diagnostic_traits missing")
        traits = {}
    for name in REQUIRED_TRAITS:
        if not _text(traits.get(name)):
            problems.append(f"diagnostic trait {name} missing")
    for name, value in traits.items():
        if not isinstance(value, str):
            problems.append(f"diagnostic trait {name} must be a string")
    candidate_sources = evidence.get("candidate_sources", [])
    if not isinstance(candidate_sources, list):
        problems.append("candidate_sources must be a separate list")
        candidate_sources = []
    for index, candidate in enumerate(candidate_sources, 1):
        if isinstance(candidate, dict) and candidate.get("review_status") == "human-reviewed-approved":
            problems.append(f"candidate source {index} cannot be marked as production-approved")
    sources = evidence.get("sources")
    independence_keys: set[str] = set()
    source_ids: set[str] = set()
    source_claims: dict[str, set[str]] = {}
    source_publishers: dict[str, str] = {}
    source_identities: dict[str, str] = {}
    if not isinstance(sources, list):
        problems.append("sources missing")
        sources = []
    for index, source in enumerate(sources, 1):
        if not isinstance(source, dict):
            problems.append("a production source is not an object")
            continue
        required_text = (
            "source_id", "title", "publisher", "publisher_id", "source_category",
            "source_type", "supports", "excerpt", "locator", "retrieval_method",
            "availability_status", "independence_key", "independence_assessment",
        )
        for field_name in required_text:
            if not _text(source.get(field_name)):
                problems.append(f"production source {index} missing {field_name}")
        if DISCOVERY_ONLY_SOURCE.search(
            f"{source.get('source_category', '')} {source.get('source_type', '')}"
        ):
            problems.append(f"production source {index} is discovery metadata, not inspected evidence")
        if not _http(source.get("url")):
            problems.append(f"production source {index} has no valid exact URL")
        if source.get("review_status") != "human-reviewed-approved":
            problems.append(f"production source {index} is not human-reviewed-approved")
        if not _approved_review(source.get("review"), required_scope="source_claims"):
            problems.append(f"production source {index} lacks explicit human source approval")
        if not isinstance(source.get("claims"), list) or not source.get("claims"):
            problems.append(f"production source {index} has no claim mapping")
        if not _iso_date(source.get("accessed_at")):
            problems.append(f"production source {index} has no valid access date")
        if not _text(source.get("published_at")):
            problems.append(f"production source {index} publication date must be recorded or unavailable")
        digest = source.get("source_sha256")
        stable_id = source.get("stable_source_id")
        if not (_text(digest) and re.fullmatch(r"[0-9a-f]{64}", digest)
                or _text(stable_id)):
            problems.append(f"production source {index} needs a content hash or stable source identifier")
        if source.get("http_status") != 200 or source.get("availability_status") != "available":
            problems.append(f"production source {index} was not successfully retrieved")
        source_id = source.get("source_id")
        if _text(source_id):
            source_ids.add(source_id)
            claims = source.get("claims", [])
            source_claims[source_id] = {claim for claim in claims if isinstance(claim, str)}
            source_publishers[source_id] = str(source.get("independence_key", "")).casefold()
            source_identities[source_id] = str(
                source.get("stable_source_id") or source.get("source_sha256") or source_id
            ).casefold()
        publisher_id = source.get("independence_key")
        if _text(publisher_id):
            independence_keys.add(publisher_id.casefold())
    identity_counts: dict[str, int] = {}
    for identity in source_identities.values():
        identity_counts[identity] = identity_counts.get(identity, 0) + 1
    for source_id, identity in source_identities.items():
        if identity_counts[identity] > 1:
            problems.append(
                f"production source {source_id} duplicates a stable source identifier or content hash; mirrors are not independent"
            )
    if len(independence_keys) < 2:
        problems.append("fewer than two independently reviewed production publishers")
    claim_support = evidence.get("claim_support")
    if not isinstance(claim_support, dict):
        problems.append("claim-specific source mapping missing")
        claim_support = {}
    for trait in REQUIRED_TRAITS:
        supporting_ids = claim_support.get(trait)
        if not isinstance(supporting_ids, list) or not supporting_ids:
            problems.append(f"no claim-specific source mapping for {trait}")
            continue
        source_id_values = {source_id for source_id in supporting_ids if isinstance(source_id, str)}
        if len(source_id_values) != len(supporting_ids) or any(
            source_id not in source_ids for source_id in source_id_values
        ):
            problems.append(f"{trait} references a non-production or unknown source")
        valid_support = {
            source_id for source_id in source_id_values
            if source_id in source_claims and trait in source_claims[source_id]
        }
        if not valid_support:
            problems.append(f"mapped source does not explicitly support {trait}")
        if trait in {"growth_habit", "leaf_arrangement", "leaf_morphology", "diagnostic_features"}:
            independent_support = {source_publishers[source_id] for source_id in valid_support
                                   if source_publishers.get(source_id)
                                   and identity_counts.get(source_identities.get(source_id, ""), 0) == 1}
            if len(independent_support) < 2:
                problems.append(f"{trait} needs two independent claim-supporting publishers")
    refs = evidence.get("reference_images")
    if not isinstance(refs, list):
        problems.append("reference_images missing")
        refs = []
    hashes: set[str] = set()
    views: set[str] = set()
    for ref in refs:
        if not isinstance(ref, dict):
            problems.append("a reference is not an object")
            continue
        required_ref_text = (
            "path", "creator", "license", "license_url", "view", "identified_taxon",
            "identification_authority", "file_format", "commercial_use", "modifications_allowed",
            "rights_basis", "image_url", "source_category", "downloaded_at",
            "collection_or_observation_date",
            "geographic_location",
        )
        if not all(_text(ref.get(k)) for k in required_ref_text) or not _http(ref.get("source_url")):
            problems.append("a reference lacks provenance, taxon, licence or use metadata")
            continue
        if not _http(ref.get("image_url")):
            problems.append(f"reference {ref['path']} has no original image URL")
        if not _iso_date(str(ref.get("downloaded_at", ""))[:10]):
            problems.append(f"reference {ref['path']} has no valid download date")
        dimensions = ref.get("image_dimensions")
        if (not isinstance(dimensions, list) or len(dimensions) != 2
                or any(not isinstance(value, int) or value <= 0 for value in dimensions)):
            problems.append(f"reference {ref['path']} has no valid image dimensions")
        if ref["view"] not in VIEWS:
            problems.append(f"reference view {ref['view']!r} is not one of {VIEWS}")
        if ref.get("ai_input_permitted") is not True:
            problems.append(f"reference {ref['path']} is not recorded as permitted for AI input")
        if ref.get("verified_reference") is not True:
            problems.append(f"reference {ref['path']} identity has not been human-verified")
        if not _approved_review(ref.get("identity_review"), required_scope="image_identity"):
            problems.append(f"reference {ref['path']} lacks explicit image identity review")
        if not _approved_review(ref.get("rights_review"), required_scope="image_rights"):
            problems.append(f"reference {ref['path']} lacks explicit image rights review")
        if (
            any("historical" in part.casefold() for part in Path(str(ref.get("path", ""))).parts)
            or "historical" in str(ref.get("source_category", "")).casefold()
        ):
            problems.append("historical artwork cannot be botanical evidence")
        path = (repo / ref["path"]).resolve()
        if repo.resolve() not in path.parents or not path.is_file():
            problems.append(f"reference file {ref['path']} not found inside the repository")
            continue
        digest = sha256_file(path)
        if not re.fullmatch(r"[0-9a-f]{64}", str(ref.get("sha256", ""))) or ref["sha256"] != digest:
            problems.append(f"reference {ref['path']} checksum differs from the recorded value")
        if digest in hashes:
            problems.append(f"reference {ref['path']} duplicates another reference")
        hashes.add(digest)
        views.add(ref["view"])
        result.reference_paths.append(path)
    if len(hashes) < 2:
        problems.append("fewer than two distinct images (reference photographs)")
    if "whole plant" not in views:
        problems.append("verified whole-plant reference photograph missing")
    if not views.intersection(CLOSE_UP_VIEWS):
        problems.append("verified diagnostic close-up reference photograph missing")
    return result


def _validated_assessment_reference_paths(evidence: dict, repo: Path) -> list[Path]:
    refs = evidence.get("reference_images", [])
    if not isinstance(refs, list):
        return []
    paths = []
    for ref in refs:
        if not isinstance(ref, dict) or not isinstance(ref.get("path"), str):
            continue
        path = (repo / ref["path"]).resolve()
        if repo.resolve() in path.parents and path.is_file():
            paths.append(path)
    return paths


def load_evidence(
    repo: Path, row: dict[str, str], evidence_dir: str = "botanical_evidence"
) -> EvidenceCheck:
    path = repo / evidence_dir / f"{keyify(row['display_name'])}.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        check = EvidenceCheck(row["plant_id"], keyify(row["display_name"]))
        check.problems.append(f"evidence unreadable: {error}")
        return check
    return check_evidence(data, row, repo)


def evidence_snapshot(check: EvidenceCheck) -> dict:
    """Hashes that bind a candidate to the exact evidence it was generated from."""
    return {
        "evidence_sha256": sha256_json(check.evidence),
        "reference_sha256": [sha256_file(p) for p in check.reference_paths],
    }


def read_registry(repo: Path) -> list[dict[str, str]]:
    with (repo / "plant_registry.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))
