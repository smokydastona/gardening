"""Stop-safe single-plant pilot: preflight, taxonomy draft, locked prompts, review package.

The pilot proves the whole chain on one plant before scaling. Every step refuses to proceed
unless identity and evidence are verified by a named person. Nothing here verifies a plant,
approves an image or treats a quality score as proof of botanical accuracy.
"""

from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Callable

from gardening.illustrations import model_manifest
from gardening.illustrations.evidence import (
    OPTIONAL_TRAITS,
    REQUIRED_TRAITS,
    load_evidence,
    read_registry,
)
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.publication_gate import keyify, sha256_file, sha256_json

PILOT_PLANT_ID = "plant-bleeding-heart"
PILOT_STYLES = ("edwardian-watercolour", "victorian-engraving")
PILOT_TRAITS = REQUIRED_TRAITS
PILOT_DIR = "plant_illustrations/pilot"
PENDING = "plant_illustrations/pending_review"
DEFAULT_MANIFEST = "comfyui/model_manifest.json"
DEFAULT_WORKFLOW = "comfyui/workflows/botanical_sdxl_img2img_2ref_v1.json"
GBIF_HOST = "api.gbif.org"
PLACEHOLDER = re.compile(
    r"verify before|species-level verification|category-level|do not infer|should be resolved|"
    r"require[sd]? (?:species|verification)|scaffold|\btbd\b|\btodo\b|placeholder|unverified",
    re.IGNORECASE,
)
AUTOMATED_REVIEWER = re.compile(
    r"bot\b|\[bot\]|copilot|github-actions|automat|\bai\b|gpt|claude|gemini", re.IGNORECASE
)
HISTORICAL_PATHS = ("historical_style_references", "_unverified")
Fetcher = Callable[[str], bytes]


def _check(name: str, ok: bool, detail: str = "") -> dict:
    return {"name": name, "ok": bool(ok), "detail": detail}


def _row(repo: Path, plant_id: str) -> dict[str, str] | None:
    return next((r for r in read_registry(repo) if r["plant_id"] == plant_id), None)


def pilot_dir(repo: Path, row: dict[str, str]) -> Path:
    return repo / PILOT_DIR / keyify(row["display_name"])


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def gbif_fetch(url: str) -> bytes:
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or parsed.hostname != GBIF_HOST:
        raise ValueError(f"refusing to fetch {url!r}: only https://{GBIF_HOST} is allowed")
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "ErringtonGardening/0.1 (https://github.com/smokydastona/gardening)"
        },
    )
    with urllib.request.urlopen(request, timeout=30) as response:  # noqa: S310 - host allowlisted above
        return response.read(5 * 1024 * 1024)


def draft_taxonomy(repo: Path, plant_id: str, fetch: Fetcher = gbif_fetch) -> dict:
    """Record what GBIF says about the registry name. A suggestion for a human, never a verification."""
    row = _row(repo, plant_id)
    if row is None:
        raise ValueError(f"unknown plant ID {plant_id}")
    candidate = row["latin_name"].strip()
    if not candidate:
        raise ValueError(f"{plant_id} has no registry Latin name candidate")
    url = f"https://{GBIF_HOST}/v1/species/match?" + urllib.parse.urlencode(
        {"name": candidate, "kingdom": "Plantae", "verbose": "true"}
    )
    match = json.loads(fetch(url).decode("utf-8"))
    reasons: list[str] = []
    if match.get("matchType") != "EXACT":
        reasons.append(f"GBIF match type is {match.get('matchType')!r}, not EXACT")
    if match.get("status") != "ACCEPTED":
        reasons.append(
            f"GBIF status is {match.get('status')!r}, not ACCEPTED (synonym, doubtful or unmatched)"
        )
    if match.get("canonicalName", "").lower() != candidate.lower():
        reasons.append(
            f"GBIF canonical name {match.get('canonicalName')!r} differs from registry {candidate!r}"
        )
    if (
        row["family"].strip()
        and match.get("family")
        and match["family"].lower() != row["family"].strip().lower()
    ):
        reasons.append(
            f"GBIF family {match.get('family')!r} differs from registry {row['family']!r}"
        )
    usage = match.get("usageKey")
    draft = {
        "plant_id": plant_id,
        "registry_latin_name_candidate": candidate,
        "registry_family": row["family"],
        "verified": False,
        "notice": "UNVERIFIED machine lookup. A named person must confirm identity against independent sources before any evidence dossier is completed.",
        "gbif_match": {
            k: match.get(k)
            for k in (
                "usageKey",
                "scientificName",
                "canonicalName",
                "rank",
                "status",
                "matchType",
                "confidence",
                "family",
                "acceptedUsageKey",
                "synonym",
            )
        },
        "reconciliation_needed": bool(reasons),
        "reconciliation_reasons": reasons,
        "suggested_sources": (
            [
                {
                    "title": f"GBIF backbone taxon {usage}",
                    "url": f"https://www.gbif.org/species/{usage}",
                    "supports": "UNVERIFIED suggestion: name status only; carries no morphology",
                }
            ]
            if usage
            else []
        ),
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    _write(pilot_dir(repo, row) / "TAXONOMY_DRAFT.json", json.dumps(draft, indent=2) + "\n")
    return draft


def _manifest_problems(repo: Path, manifest: Path | None, workflow: Path | None) -> list[str]:
    manifest = manifest or repo / DEFAULT_MANIFEST
    workflow = workflow or repo / DEFAULT_WORKFLOW
    try:
        loaded = model_manifest.load_manifest(manifest)
        data = json.loads(workflow.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [str(error)]
    return model_manifest.check_workflow(data, workflow, loaded)


def preflight(
    repo: Path,
    plant_id: str = PILOT_PLANT_ID,
    *,
    manifest: Path | None = None,
    workflow: Path | None = None,
    require_model: bool = True,
    write: bool = True,
) -> dict:
    checks: list[dict] = []
    row = _row(repo, plant_id)
    checks.append(_check("registry entry exists", row is not None, plant_id))
    if row is None:
        return {"plant_id": plant_id, "ok": False, "checks": checks}
    evidence_check = load_evidence(repo, row)
    evidence = evidence_check.evidence or {}
    automated = evidence_check.assessment is not None
    checks.append(
        _check(
            "evidence gate (taxon, traits, sources, references, human verification)",
            evidence_check.eligible,
            "; ".join(evidence_check.problems[:6]),
        )
    )

    traits = (
        evidence.get("diagnostic_traits", {})
        if isinstance(evidence.get("diagnostic_traits"), dict)
        else {}
    )
    missing = [] if automated else [
        t for t in PILOT_TRAITS if not isinstance(traits.get(t), str) or not traits[t].strip()
    ]
    checks.append(
        _check(
            "pilot morphology complete (habit, leaves, flower, fruit/seed, rhizome)",
            not missing,
            ", ".join(missing),
        )
    )
    placeholders = [
        t
        for t, v in traits.items()
        if t != "known_variation_or_uncertainty" and isinstance(v, str) and PLACEHOLDER.search(v)
    ]
    checks.append(
        _check("no registry placeholder text in traits", not placeholders, ", ".join(placeholders))
    )

    candidate = row["latin_name"].strip()
    accepted = str(evidence.get("accepted_name", "")).strip()
    reconciliation = str(evidence.get("name_reconciliation", "")).strip()
    draft_path = pilot_dir(repo, row) / "TAXONOMY_DRAFT.json"
    needs_reconciling = bool(accepted) and accepted.lower() != candidate.lower()
    if draft_path.is_file():
        try:
            needs_reconciling = needs_reconciling or bool(
                json.loads(draft_path.read_text(encoding="utf-8")).get("reconciliation_needed")
            )
        except ValueError:
            checks.append(_check("taxonomy draft readable", False, str(draft_path)))
    identity_ok = bool(accepted) and (
        not needs_reconciling or bool(reconciliation)
        or (automated and evidence_check.eligible)
    )
    checks.append(
        _check(
            "identity consistent with registry (or reconciled in writing)",
            identity_ok,
            f"registry {candidate!r}, evidence {accepted!r}"
            + (
                "; add a name_reconciliation note"
                if needs_reconciling and not reconciliation
                else ""
            ),
        )
    )

    human = (
        evidence.get("human_verification")
        if isinstance(evidence.get("human_verification"), dict)
        else {}
    )
    reviewer = str(human.get("reviewer", "")).strip()
    try:
        date.fromisoformat(str(human.get("date", "")).strip())
        dated = True
    except ValueError:
        dated = False
    if not automated:
        checks.append(
            _check(
                "verified by a named person with an ISO date",
                bool(reviewer) and not AUTOMATED_REVIEWER.search(reviewer) and dated,
                reviewer,
            )
        )

    refs = [
        r
        for r in evidence.get("reference_images", [])
        if isinstance(r, dict) and str(r.get("path", "")).strip()
    ]
    historical = [
        r.get("path", "")
        for r in refs
        if any(part in str(r.get("path", "")) for part in HISTORICAL_PATHS)
    ]
    checks.append(
        _check(
            "no historical artwork used as botanical evidence",
            not historical,
            ", ".join(historical),
        )
    )
    views = {r.get("view") for r in refs}
    checks.append(
        _check(
            "whole-plant and diagnostic close-up references present",
            "whole plant" in views and bool(views - {"whole plant"}),
            ", ".join(sorted(map(str, views))),
        )
    )

    if require_model:
        problems = _manifest_problems(repo, manifest, workflow)
        checks.append(
            _check(
                "model, workflow and licence cleared by the manifest",
                not problems,
                "; ".join(problems[:4]),
            )
        )
    report = {
        "plant_id": plant_id,
        "ok": all(c["ok"] for c in checks),
        "checks": checks,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    if write:
        directory = pilot_dir(repo, row)
        _write(directory / "PREFLIGHT.json", json.dumps(report, indent=2) + "\n")
        lines = [
            f"# Pilot preflight: {plant_id}",
            "",
            "**Result: "
            + ("PASS" if report["ok"] else "STOPPED - nothing will be generated")
            + "**",
            "",
        ]
        lines += [
            f"- {'PASS' if c['ok'] else 'FAIL'} - {c['name']}"
            + (f" ({c['detail']})" if c["detail"] and not c["ok"] else "")
            for c in checks
        ]
        _write(directory / "PREFLIGHT.md", "\n".join(lines) + "\n")
    return report


def locked_prompts(repo: Path, plant_id: str = PILOT_PLANT_ID, *, write: bool = True) -> dict:
    """Prompts built only from verified traits for both pilot styles; refuses otherwise."""
    report = preflight(repo, plant_id, require_model=False, write=write)
    if not report["ok"]:
        failed = "; ".join(c["name"] for c in report["checks"] if not c["ok"])
        raise ValueError(f"pilot stopped, prompts not built: {failed}")
    row = _row(repo, plant_id)
    check = load_evidence(repo, row)
    traits = check.prompt_evidence["diagnostic_traits"]
    record: dict = {
        "plant_id": plant_id,
        "evidence_sha256": sha256_json(check.evidence),
        "styles": {},
    }
    for style in PILOT_STYLES:
        spec = build_prompt(
            check.prompt_evidence, row["category"], row.get("subcategory", ""), style_id=style
        )
        absent = [
            t
            for t in (*PILOT_TRAITS, *OPTIONAL_TRAITS)
            if isinstance(traits.get(t), str)
            and traits[t].strip()
            and traits[t].strip() not in spec["prompt"]
        ]
        if absent:
            raise ValueError(f"prompt for {style} omits verified traits: {absent}")
        record["styles"][style] = {
            "prompt_sha256": spec["prompt_sha256"],
            "prompt_version": spec["prompt_version"],
            "art_direction": spec["art_direction"],
            "prompt": spec["prompt"],
        }
    if write:
        _write(pilot_dir(repo, row) / "PROMPT_PROVENANCE.json", json.dumps(record, indent=2) + "\n")
    return record


def pilot_candidates(repo: Path, row: dict[str, str]) -> list[dict]:
    directory = repo / PENDING / keyify(row["display_name"])
    found = []
    for sidecar in sorted(directory.glob("*.json")) if directory.is_dir() else []:
        try:
            data = json.loads(sidecar.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if data.get("art_direction", {}).get("style_id") in PILOT_STYLES:
            data["_sidecar"] = sidecar
            found.append(data)
    return found


def review_package(repo: Path, plant_id: str = PILOT_PLANT_ID) -> Path:
    """Feature-by-feature human checklist. Verdict fields stay blank; nothing is approved."""
    row = _row(repo, plant_id)
    if row is None:
        raise ValueError(f"unknown plant ID {plant_id}")
    candidates = pilot_candidates(repo, row)
    if not candidates:
        raise ValueError("no pilot candidates exist to review")
    check = load_evidence(repo, row)
    evidence = check.evidence or {}
    current_sha = sha256_json(evidence) if evidence else ""
    traits = (
        evidence.get("diagnostic_traits", {})
        if isinstance(evidence.get("diagnostic_traits"), dict)
        else {}
    )
    sources = [s for s in evidence.get("sources", []) if isinstance(s, dict)]
    refs = [r for r in evidence.get("reference_images", []) if isinstance(r, dict)]
    package: dict = {
        "plant_id": plant_id,
        "approval": "none - human decision required",
        "candidates": [],
    }
    lines = [
        f"# Pilot review package: {row['display_name']} ({row['latin_name']})",
        "",
        "Nothing here is approved. Mechanical scores and attractive styling are not proof of accuracy.",
        "Reject any plate in which a diagnostic feature cannot be matched to the evidence.",
        "",
        "## Evidence",
    ]
    lines += [f"- Source: {s.get('title')} <{s.get('url')}> - {s.get('supports')}" for s in sources]
    lines += [
        f"- Reference ({r.get('view')}): `{r.get('path')}` by {r.get('creator')}, {r.get('license')}, <{r.get('source_url')}>"
        for r in refs
    ]
    for data in candidates:
        image = data["_sidecar"].with_suffix(".png")
        problems = []
        if not image.is_file() or sha256_file(image) != data.get("image_sha256"):
            problems.append("image missing or changed since generation")
        if data.get("evidence_sha256") != current_sha:
            problems.append("evidence has changed since generation (stale)")
        entry = {
            "file": image.relative_to(repo).as_posix(),
            "style": data["art_direction"]["style_id"],
            "image_sha256": data.get("image_sha256"),
            "model": data.get("model"),
            "backend": data.get("backend"),
            "seed": data.get("seed"),
            "provider_parameters": data.get("provider_parameters"),
            "prompt_sha256": data.get("prompt_sha256"),
            "evidence_sha256": data.get("evidence_sha256"),
            "mechanical_failures": data.get("mechanical_failures"),
            "integrity_problems": problems,
            "checklist": [
                {"feature": name, "claimed_in_evidence": text, "verdict": "", "note": ""}
                for name, text in traits.items()
                if isinstance(text, str) and text.strip()
            ],
        }
        package["candidates"].append(entry)
        lines += [
            "",
            f"## {entry['style']} - `{entry['file']}`",
            "",
            f"model {entry['model']} ({entry['backend']}), seed {entry['seed']}, image sha256 `{entry['image_sha256']}`, prompt sha256 `{entry['prompt_sha256']}`",
        ]
        if problems:
            lines.append("**INTEGRITY PROBLEM: " + "; ".join(problems) + " - do not review.**")
        lines += [
            "",
            "| Feature | Evidence says | Depicted correctly? (yes/no/absent) | Notes |",
            "|---|---|---|---|",
        ]
        lines += [
            f"| {c['feature'].replace('_', ' ')} | {c['claimed_in_evidence'].replace('|', '/')} |  |  |"
            for c in entry["checklist"]
        ]
        lines.append("| anything depicted that the evidence does not describe |  |  |  |")
    directory = pilot_dir(repo, row)
    _write(directory / "REVIEW_PACKAGE.json", json.dumps(package, indent=2) + "\n")
    _write(directory / "REVIEW_PACKAGE.md", "\n".join(lines) + "\n")
    return directory / "REVIEW_PACKAGE.md"
