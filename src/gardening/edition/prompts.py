"""Illustration prompt production for the complete edition.

Prompts only request candidate images. A plant prompt is produced for a plant only when its
taxonomy is verified, because the illustration policy forbids drawing from an unresolved name.
"""

from __future__ import annotations

import csv
from pathlib import Path

from gardening.edition.gate import VERIFIED

MASTER_STYLE = """ERRINGTON_MASTER_STYLE_V1

Create a scientifically accurate botanical illustration suitable for publication in the
Errington Complete Gardening Handbook.

Victorian botanical field-journal style. Graphite construction beneath fine pen and ink.
Subtle watercolor. Museum-quality botanical plate. Natural parchment paper background in
cream archival paper coloration. Field-guide realism. Educational clarity above decoration.
Consistent margins, line weights, and labeling style. Print-resolution quality.
No modern infographic style, digital-art appearance, AI-art artifacts, or fantasy elements.
All structures anatomically correct. No invented plant morphology.
Handwritten field-note annotations only if specifically requested."""

PUBLICATION_FOOTER = """Publication Requirements:
Must be suitable for encyclopedia publication and useful as a teaching illustration.
Must not introduce unsupported botanical claims and must match accepted taxonomic references.
If uncertainty exists, render only verified structures. Do not invent morphology.
Do not infer missing characteristics.
Maintain stylistic consistency with all other Errington illustrations."""

QC_BLOCK = """IMAGE_QC_CHECK (human review; generation does not approve an image)
Verify: botanical accuracy; label readability; scientific correctness; consistent style;
parchment background; no AI artifacts; no anatomical errors; print suitability;
educational usefulness."""

PLANT_TEMPLATES = {
    "plant-plate": (
        "PLANT_PLATE_STANDARD",
        "Show: entire mature plant; root system; stem structure; leaf arrangement; flower "
        "anatomy; fruit; seed. Include scale bars, a habit silhouette, and educational labels.",
    ),
    "lifecycle": (
        "PLANT_LIFECYCLE_STANDARD",
        "Multi-panel life cycle at identical scale: 1 seed; 2 germination; 3 cotyledon; "
        "4 seedling; 5 juvenile; 6 mature growth; 7 flowering; 8 fruiting; 9 dormancy.",
    ),
    "root": (
        "ROOT_ARCHITECTURE_PLATE",
        "Show: root depth; root spread; feeder roots; storage roots where present; "
        "cross-sectional soil context.",
    ),
    "pollinator": (
        "POLLINATOR_INTERACTION_PLATE",
        "Show: flower; nectar structures; pollen structures; likely pollinator access; cross section.",
    ),
    "disease": (
        "PLANT_DISEASE_REFERENCE",
        "Labeled comparison plate: healthy leaf; early, moderate, and advanced disease. Depict "
        "only diseases supported by a cited claim for this species.",
    ),
    "pest": (
        "PEST_REFERENCE_PLATE",
        "Show: pest; life stages; damage pattern; healthy comparison; scientific labels. "
        "Depict only pests supported by a cited claim for this host.",
    ),
    "photo-target": (
        "PHOTO_TARGET_PLATE",
        "Illustrated placeholder documenting a photograph still required (not a substitute): "
        "seed; seedling; juvenile growth; mature plant; flower; fruit; seed head; root system; "
        "winter appearance; disease, pest, and deficiency examples; harvest-ready example.",
    ),
}

GENERIC_TEMPLATES = {
    "nutrient-deficiency": (
        "NUTRIENT_DEFICIENCY_PLATE",
        "Educational comparison of healthy growth with nitrogen, phosphorus, potassium, iron, "
        "and magnesium deficiency symptoms on one representative leaf form.",
    ),
    "journal-bed-map": (
        "FIELD_JOURNAL_BEDMAP",
        "Hand-drawn garden plan with paths, beds, north arrow, scale, and annotations; "
        "field notebook appearance.",
    ),
    "journal-rotation": (
        "FIELD_JOURNAL_ROTATION",
        "Four-year crop rotation diagram with plant-family blocks; notebook style.",
    ),
    "journal-irrigation": (
        "FIELD_JOURNAL_IRRIGATION",
        "Raised bed with drip line, catch cups, and moisture inspection points.",
    ),
}


def _compose(code: str, body: str, subject: str = "") -> str:
    parts = [MASTER_STYLE, code]
    if subject:
        parts.append(subject)
    parts += [body, PUBLICATION_FOOTER, QC_BLOCK]
    return "\n\n".join(parts) + "\n"


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def generate_prompts(
    repository: Path,
    output: Path,
    plants: set[str] | None = None,
    allow_unverified: bool = False,
) -> tuple[int, list[str]]:
    """Write prompt files; return (written count, blocked plant descriptions)."""
    register = {r["plant_id"]: r for r in _rows(repository / "plant_verification_register.csv")}
    if plants and (unknown := plants - register.keys()):
        raise ValueError(f"unknown plant ID(s): {', '.join(sorted(unknown))}")
    written, blocked = 0, []
    manifest: list[list[str]] = []

    def emit(kind: str, name: str, text: str, status: str) -> None:
        nonlocal written
        path = output / kind / f"{name}.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        manifest.append([kind, name, str(path.relative_to(output)), status])
        written += 1

    for plant in _rows(repository / "plant_registry_enriched.csv"):
        pid = plant["plant_id"]
        if plants and pid not in plants:
            continue
        verified = register[pid]["taxonomy_status"].strip().lower() in VERIFIED
        if not verified and not allow_unverified:
            blocked.append(f"{pid} ({register[pid]['taxonomy_status']})")
            continue
        status = "taxonomy-verified" if verified else "NAME-UNVERIFIED-CANDIDATE"
        subject = f"Species: {plant['latin_name']}\nCommon name: {plant['display_name']}"
        if not verified:
            subject += (
                "\nNAME UNVERIFIED: render only structures documented for the cited genus; "
                "leave unresolved callouts blank."
            )
        for kind, (code, body) in PLANT_TEMPLATES.items():
            if kind == "pollinator" and plant["category"] == "vegetable":
                continue
            emit(kind, pid, _compose(code, body, subject), status)

    if not plants:
        for kind, (code, body) in GENERIC_TEMPLATES.items():
            emit("generic", kind, _compose(code, body), "generic")
        for fig in _rows(repository / "educational_figures" / "figure_manifest.csv"):
            body = (
                f"Figure: {fig['title']}\nObjective: {fig['description']}\n"
                "Audience: home gardeners. Scientifically accurate, cross sections where "
                "useful, sequential numbering, accessibility-friendly labeling."
            )
            emit(
                "figure", fig["figure_id"], _compose("EDUCATIONAL_FIGURE_STANDARD", body), "figure"
            )

    output.mkdir(parents=True, exist_ok=True)
    with (output / "PROMPT_MANIFEST.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(["kind", "id", "file", "status"])
        writer.writerows(manifest)
    return written, blocked
