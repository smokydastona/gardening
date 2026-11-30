"""Botanical evidence records that gate illustration generation.

A record is eligible only when a human has verified the taxon, the diagnostic traits are
filled, at least two sources on distinct hosts support them, and at least two distinct,
licensed reference photographs exist whose licence permits use as AI input. Eligibility
authorises generating a *candidate*; it never approves an image.
"""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import urlparse

from gardening.illustrations.publication_gate import keyify, sha256_file, sha256_json

REQUIRED_TRAITS = ("growth_habit", "leaf_arrangement", "leaf_morphology", "diagnostic_features")
OPTIONAL_TRAITS = (
    "flower_structure",
    "fruit_or_seed_structure",
    "root_or_storage_structure",
    "stem_characteristics",
    "inflorescence",
    "known_variation_or_uncertainty",
)
VIEWS = (
    "whole plant",
    "leaf close-up",
    "flower close-up",
    "stem or branching",
    "fruit or seed",
    "root",
    "diagnostic close-up",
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

    @property
    def eligible(self) -> bool:
        return not self.problems


def _text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _http(value: object) -> bool:
    if not _text(value):
        return False
    parsed = urlparse(str(value))
    return parsed.scheme in ("http", "https") and bool(parsed.netloc)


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
    if evidence.get("taxon_verified") is not True:
        problems.append("taxon not verified by a human")
    for name in ("accepted_name", "taxonomic_authority"):
        if not _text(evidence.get(name)):
            problems.append(f"{name} missing")
    human = evidence.get("human_verification")
    if not isinstance(human, dict) or not all(
        _text(human.get(k)) for k in ("reviewer", "date", "notes")
    ):
        problems.append("human_verification incomplete")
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
    sources = evidence.get("sources")
    hosts: set[str] = set()
    if not isinstance(sources, list):
        problems.append("sources missing")
        sources = []
    for source in sources:
        if not (
            isinstance(source, dict)
            and _text(source.get("title"))
            and _text(source.get("supports"))
            and _http(source.get("url"))
        ):
            problems.append("a source lacks title, supports or a valid URL")
            continue
        hosts.add(urlparse(source["url"]).netloc.lower().removeprefix("www."))
    if len(hosts) < 2:
        problems.append("fewer than two independent source hosts")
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
        if not all(_text(ref.get(k)) for k in ("path", "creator", "license", "view")) or not _http(
            ref.get("source_url")
        ):
            problems.append("a reference lacks path, creator, licence, view or source URL")
            continue
        if ref["view"] not in VIEWS:
            problems.append(f"reference view {ref['view']!r} is not one of {VIEWS}")
        if ref.get("ai_input_permitted") is not True:
            problems.append(f"reference {ref['path']} is not recorded as permitted for AI input")
        path = (repo / ref["path"]).resolve()
        if repo.resolve() not in path.parents or not path.is_file():
            problems.append(f"reference file {ref['path']} not found inside the repository")
            continue
        digest = sha256_file(path)
        if ref.get("sha256") and ref["sha256"] != digest:
            problems.append(f"reference {ref['path']} checksum differs from the recorded value")
        if digest in hashes:
            problems.append(f"reference {ref['path']} duplicates another reference")
        hashes.add(digest)
        views.add(ref["view"])
        result.reference_paths.append(path)
    if len(hashes) < 2:
        problems.append("fewer than two distinct reference photographs")
    return result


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
