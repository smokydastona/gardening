"""Reproducible pilot benchmark across botanical forms.

Rows describe what actually exists: evidence status, generated candidates and measured
mechanical results. Human fidelity scores are read from
``plant_illustrations/reports/benchmark_scores.csv`` when a reviewer has entered them; they
are never computed or invented, and an unscored cell says so.
"""

from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from pathlib import Path

from PIL import Image

from gardening.illustrations import manager
from gardening.illustrations.evidence import load_evidence, read_registry
from gardening.illustrations.publication_gate import keyify, sha256_file, sha256_json

PILOT = (
    ("flowering perennial", "Iris"),
    ("shrub", "Forsythia"),
    ("tree", "Magnolia"),
    ("bulb", "Daffodil"),
    ("vegetable", "Carrots"),
    ("fruit", "Strawberries"),
    ("herb", "Thyme"),
    ("climbing plant", "Clematis montana"),
    ("fern", "Ferns"),
    ("native Vancouver Island species", "Trillium"),
)
SCORE_FIELDS = (
    "botanical_fidelity",
    "leaf_accuracy",
    "flower_accuracy",
    "growth_habit",
    "reference_adherence",
    "historical_style_fidelity",
    "detail_quality",
    "print_suitability",
    "repeatability",
)
SCORES_CSV = "plant_illustrations/reports/benchmark_scores.csv"
OUT_CSV = "reports/ILLUSTRATION_GENERATION_BENCHMARK.csv"
OUT_MD = "reports/ILLUSTRATION_GENERATION_BENCHMARK.md"
FIELDS = [
    "form",
    "plant_id",
    "display_name",
    "evidence_status",
    "run_group",
    "candidates",
    "candidate_set_sha256",
    "evidence_sha256",
    "native_dimensions",
    "mechanical_failures",
    "reviewer",
    "reviewed_at_utc",
    *SCORE_FIELDS,
    "status",
]


def _scores(repo: Path) -> dict[tuple[str, str], dict[str, str]]:
    path = repo / SCORES_CSV
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    scores = {}
    for row in rows:
        key = (row["plant_id"], row["run_group"])
        if key in scores:
            raise ValueError(f"duplicate benchmark score for {key}")
        scores[key] = row
    return scores


def _review_matches(row: dict[str, str], candidate_set_sha256: str) -> bool:
    if (
        not (row.get("reviewer") or "").strip()
        or row.get("candidate_set_sha256") != candidate_set_sha256
    ):
        return False
    try:
        reviewed = datetime.fromisoformat((row.get("reviewed_at_utc") or "").replace("Z", "+00:00"))
    except ValueError:
        return False
    return reviewed.utcoffset() == timedelta(0) and any(
        (row.get(field) or "").strip() for field in SCORE_FIELDS
    )


def run_benchmark(repo: Path) -> list[dict]:
    registry = {r["display_name"]: r for r in read_registry(repo)}
    scores = _scores(repo)
    rows: list[dict] = []
    for form, name in PILOT:
        if name not in registry:
            raise ValueError(f"pilot plant {name!r} is not in the registry")
        row = registry[name]
        check = load_evidence(repo, row)
        evidence = "eligible" if check.eligible else f"blocked: {check.problems[0]}"
        groups: dict[str, list[tuple[dict, dict]]] = {}
        folder = repo / manager.PENDING / keyify(name)
        for image in sorted(folder.glob("*.png")) if folder.is_dir() else []:
            if not image.with_suffix(".json").is_file():
                raise ValueError(f"benchmark candidate is missing its sidecar: {image}")
        for sidecar in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            image = sidecar.with_suffix(".png")
            if (
                not isinstance(meta, dict)
                or meta.get("plant_id") != row["plant_id"]
                or meta.get("file") != image.name
                or meta.get("status") != "pending-human-review"
                or not image.is_file()
                or meta.get("image_sha256") != sha256_file(image)
                or not isinstance(meta.get("evidence"), dict)
                or meta.get("evidence_sha256") != sha256_json(meta["evidence"])
            ):
                raise ValueError(f"invalid benchmark candidate or sidecar: {sidecar}")
            try:
                with Image.open(image) as opened:
                    if opened.format != "PNG":
                        raise ValueError(f"benchmark candidate is not a PNG: {image}")
                    opened.verify()
            except OSError as error:
                raise ValueError(f"unreadable benchmark candidate: {image}") from error
            workflow = (meta.get("provider_parameters") or {}).get("workflow_sha256", "")[:8]
            group = (
                f"{meta.get('backend')}/{meta.get('model')}"
                + (f"/w{workflow}" if workflow else "")
                + f"/{(meta.get('art_direction') or {}).get('style_id', '')}"
                + f"/e{meta['evidence_sha256']}"
            )
            groups.setdefault(group, []).append(
                (
                    meta,
                    {
                        "file": image.name,
                        "image_sha256": meta["image_sha256"],
                        "sidecar_sha256": sha256_file(sidecar),
                    },
                )
            )
        if not groups:
            rows.append(
                {
                    "form": form,
                    "plant_id": row["plant_id"],
                    "display_name": name,
                    "evidence_status": evidence,
                    "run_group": "",
                    "candidates": 0,
                    "candidate_set_sha256": "",
                    "evidence_sha256": "",
                    "native_dimensions": "",
                    "mechanical_failures": "",
                    "reviewer": "",
                    "reviewed_at_utc": "",
                    **{f: "NOT_RUN" for f in SCORE_FIELDS},
                    "status": "NOT_RUN: evidence incomplete"
                    if not check.eligible
                    else "NOT_RUN: no candidates generated",
                }
            )
            continue
        for group, candidates in sorted(groups.items()):
            metas = [meta for meta, _ in candidates]
            fingerprint = sha256_json([binding for _, binding in candidates])
            recorded = scores.get((row["plant_id"], group), {})
            human = recorded if _review_matches(recorded, fingerprint) else {}
            inspection = [m.get("automated_inspection") or {} for m in metas]
            rows.append(
                {
                    "form": form,
                    "plant_id": row["plant_id"],
                    "display_name": name,
                    "evidence_status": evidence,
                    "run_group": group,
                    "candidates": len(metas),
                    "candidate_set_sha256": fingerprint,
                    "evidence_sha256": ";".join(sorted({m["evidence_sha256"] for m in metas})),
                    "native_dimensions": ";".join(
                        sorted(
                            {"x".join(map(str, i.get("native_dimensions", []))) for i in inspection}
                        )
                    ),
                    "mechanical_failures": ";".join(
                        sorted({f for m in metas for f in m.get("mechanical_failures", [])})
                    ),
                    "reviewer": human.get("reviewer", ""),
                    "reviewed_at_utc": human.get("reviewed_at_utc", ""),
                    **{f: human.get(f) or "NOT_SCORED" for f in SCORE_FIELDS},
                    "status": "scored by human reviewer"
                    if human
                    else "recorded score invalid or stale; awaiting human scoring"
                    if recorded
                    else "generated; awaiting human scoring",
                }
            )
    return rows


def write_benchmark(repo: Path, rows: list[dict]) -> None:
    (repo / OUT_CSV).parent.mkdir(parents=True, exist_ok=True)
    with (repo / OUT_CSV).open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    run = [r for r in rows if r["candidates"]]
    lines = [
        "# Illustration generation benchmark",
        "",
        f"Pilot forms: {len(PILOT)}. Rows with generated candidates: {len(run)}.",
        "Scores are human-entered (`"
        + SCORES_CSV
        + "`), bound to the exact candidate set and sidecars; no score is computed or inferred, and no model is ranked here.",
        "A plant only enters generation when its evidence dossier passes; a similarity score never verifies anatomy.",
        "",
        "| Form | Plant | Evidence | Run group | Candidates | Status |",
        "|---|---|---|---|---|---|",
        *(
            f"| {r['form']} | {r['display_name']} | {r['evidence_status']} | {r['run_group'] or '—'} | {r['candidates']} | {r['status']} |"
            for r in rows
        ),
        "",
        "Regenerate with `gardening illustrations benchmark`. Comparative contact sheets are written by",
        "`gardening illustrations audit-candidates` under `plant_illustrations/reports/contact_sheets/`.",
    ]
    (repo / OUT_MD).write_text("\n".join(lines) + "\n", encoding="utf-8")
