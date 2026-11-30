"""Reproducible pilot benchmark across botanical forms.

Rows describe what actually exists: evidence status, generated candidates and measured
mechanical results. Human fidelity scores are read from
``plant_illustrations/reports/benchmark_scores.csv`` when a reviewer has entered them; they
are never computed or invented, and an unscored cell says so.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

from gardening.illustrations import manager
from gardening.illustrations.evidence import load_evidence, read_registry
from gardening.illustrations.publication_gate import keyify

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
    "native_dimensions",
    "mechanical_failures",
    *SCORE_FIELDS,
    "status",
]


def _scores(repo: Path) -> dict[tuple[str, str], dict[str, str]]:
    path = repo / SCORES_CSV
    if not path.is_file():
        return {}
    with path.open(newline="", encoding="utf-8") as handle:
        return {(r["plant_id"], r["run_group"]): r for r in csv.DictReader(handle)}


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
        groups: dict[str, list[dict]] = {}
        folder = repo / manager.PENDING / keyify(name)
        for sidecar in sorted(folder.glob("*.json")) if folder.is_dir() else []:
            meta = json.loads(sidecar.read_text(encoding="utf-8"))
            workflow = (meta.get("provider_parameters") or {}).get("workflow_sha256", "")[:8]
            group = (
                f"{meta.get('backend')}/{meta.get('model')}"
                + (f"/w{workflow}" if workflow else "")
                + f"/{(meta.get('art_direction') or {}).get('style_id', '')}"
            )
            groups.setdefault(group, []).append(meta)
        if not groups:
            rows.append(
                {
                    "form": form,
                    "plant_id": row["plant_id"],
                    "display_name": name,
                    "evidence_status": evidence,
                    "run_group": "",
                    "candidates": 0,
                    "native_dimensions": "",
                    "mechanical_failures": "",
                    **{f: "NOT_RUN" for f in SCORE_FIELDS},
                    "status": "NOT_RUN: evidence incomplete"
                    if not check.eligible
                    else "NOT_RUN: no candidates generated",
                }
            )
            continue
        for group, metas in sorted(groups.items()):
            human = scores.get((row["plant_id"], group), {})
            inspection = [m.get("automated_inspection") or {} for m in metas]
            rows.append(
                {
                    "form": form,
                    "plant_id": row["plant_id"],
                    "display_name": name,
                    "evidence_status": evidence,
                    "run_group": group,
                    "candidates": len(metas),
                    "native_dimensions": ";".join(
                        sorted(
                            {"x".join(map(str, i.get("native_dimensions", []))) for i in inspection}
                        )
                    ),
                    "mechanical_failures": ";".join(
                        sorted({f for m in metas for f in m.get("mechanical_failures", [])})
                    ),
                    **{f: human.get(f) or "NOT_SCORED" for f in SCORE_FIELDS},
                    "status": "scored by human reviewer"
                    if human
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
        + "`); no score is computed or inferred, and no model is ranked here.",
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
