"""Structured, evidence-only prompt generation for botanical plates (sections A-F)."""

from __future__ import annotations

import hashlib

from gardening.illustrations.art_direction import (
    IllustrationSubject,
    SubjectKind,
)
from gardening.illustrations.art_direction import (
    build_prompt as build_art_direction_prompt,
)
from gardening.illustrations.art_direction.style_validation import load_style_configuration
from gardening.illustrations.evidence import OPTIONAL_TRAITS, REQUIRED_TRAITS, template_for

PROMPT_VERSION = "4.0"

PRIORITY = (
    "Priority order when requirements conflict: BOTANICAL EVIDENCE > SPECIES IDENTITY > MORPHOLOGY > "
    "COMPOSITION > HISTORICAL STYLE > DECORATIVE TREATMENT. Never trade accuracy for appearance; "
    "if a feature is not documented below, leave it out."
)

COMPOSITION = {
    "vegetable": "one whole plant at harvest-relevant stage, with the edible part drawn at the same scale as the plant, plus only documented leaf, flower or seed details",
    "herb": "one whole plant with its leaf form clearly shown, plus documented flower and seed details",
    "fruit": "a fruiting branch or whole plant showing documented foliage, flower and fruit together",
    "annual": "one whole flowering plant, upright, with a documented flower detail",
    "perennial": "one whole plant in its documented flowering habit, with a documented basal-leaf or crown detail",
    "bulb": "the whole plant above ground together with the documented bulb, corm or tuber below",
    "woody": "a representative flowering or fruiting branch and, only if documented, a leaf or bark detail",
    "tree": "a representative leafy branch with documented flowers or fruit, and a bark or bud detail only if documented; the whole mature tree only if its habit is documented",
    "shrub": "a representative flowering or fruiting stem with documented leaf arrangement, plus the documented overall shrub habit as a small secondary silhouette only if documented",
    "fern": "one whole frond showing the documented division of the blade (pinnate/bipinnate) and, only if documented, a rhizome or sorus detail; ferns have no flowers or seeds, so draw none",
    "grass": "a culm with documented leaf blades, ligule or collar detail only if documented, and the documented inflorescence (panicle, raceme or spike)",
    "native": "one whole plant in its documented natural habit, with documented flower and fruit details",
    "climber": "a documented climbing stem with its attachment method visible, with leaves and flowers or fruit as documented",
    "ornamental": "one whole plant in its documented habit, with documented flower and foliage details",
}

RESTRICTIONS = (
    "Accuracy restrictions: draw only features listed in the specification. Do not invent organs, "
    "flowers, fruit or roots; do not alter leaf arrangement or petal number; do not mix species; "
    "do not show contradictory developmental stages; add no decorative botanical extras; "
    "omit any feature that is not documented."
)

OUTPUT_RULES = (
    "Output restrictions: no lettering of any kind, no text, no labels, no names, no watermark, "
    "no signature, no border, no unrelated objects, no photograph or 3-D render look."
)


def build_prompt(
    evidence: dict,
    category: str,
    subcategory: str,
    *,
    has_style_reference: bool = False,
    style_id: str = "edwardian-watercolour",
) -> dict:
    traits = evidence["diagnostic_traits"]
    assessment = evidence.get("_assessment", {})
    supported = assessment.get("supported_claims") if isinstance(assessment, dict) else None
    if not isinstance(supported, dict):
        supported = None
    template = template_for(category, subcategory, evidence)
    morphology = [
        f"- {name.replace('_', ' ')}: {traits[name].strip()}"
        for name in (*REQUIRED_TRAITS, *OPTIONAL_TRAITS)
        if isinstance(traits.get(name), str) and traits[name].strip()
        and (supported is None or supported.get(name) == traits[name])
    ]
    configuration = load_style_configuration()
    subject = IllustrationSubject(
        name=evidence["display_name"],
        accepted_name=evidence["accepted_name"],
        authority=evidence["taxonomic_authority"],
        cultivar_or_group=evidence.get("cultivar_or_group", ""),
        morphology={
            name.replace("_", " "): traits[name]
            for name in (*REQUIRED_TRAITS, *OPTIONAL_TRAITS)
            if name != "known_variation_or_uncertainty"
            if isinstance(traits.get(name), str) and traits[name].strip()
            and (supported is None or supported.get(name) == traits[name])
        },
        kind=SubjectKind.BOTANICAL_PLATE,
        uncertainty=traits.get("known_variation_or_uncertainty", ""),
    )
    art_direction = build_art_direction_prompt(subject, style_id, configuration=configuration)
    if has_style_reference:
        art_direction += (
            "\n\nSTYLE REFERENCE POLICY: the supplied style reference controls visual "
            "treatment only; it is never botanical evidence."
        )
    refs = [r for r in evidence.get("reference_images", []) if isinstance(r, dict)]
    views = sorted({str(r.get("view", "")).strip() for r in refs if str(r.get("view", "")).strip()})
    stage = (
        str(evidence.get("depicted_stage", "")).strip()
        or "the documented mature condition only; do not mix seasonal stages that are not documented together"
    )
    uncertainty_value = traits.get("known_variation_or_uncertainty", "")
    uncertainty = (
        str(uncertainty_value).strip()
        if supported is None or supported.get("known_variation_or_uncertainty") == uncertainty_value
        else ""
    )
    sections = {
        "0_priority": PRIORITY,
        "A_subject_identity": (
            f"Subject: {evidence['display_name']}, accepted name {evidence['accepted_name']} "
            f"{evidence['taxonomic_authority']}; cultivar or group: "
            f"{evidence.get('cultivar_or_group') or 'not specified'}."
        ),
        "B_morphology": "Verified morphology (draw nothing beyond this):\n" + "\n".join(morphology),
        "B2_stage_and_uncertainty": (
            f"Developmental stage: {stage}. "
            + (
                f"Documented variation or uncertainty (do not resolve it by invention): {uncertainty}"
                if uncertainty
                else "No variation is documented; do not introduce any."
            )
        ),
        "B3_reference_interpretation": (
            "Reference photographs supplied show: "
            + (", ".join(views) or "no classified views")
            + ". "
            "Use them for species identity, proportions and only the structures they actually show. "
            "Copy structure, not photographic lighting, backgrounds, colour casts or incidental objects; "
            "do not copy any text, other plants or insects visible in them."
        ),
        "C_composition": f"Composition ({template}): {COMPOSITION[template]}. Natural orientation and proportions as documented.",
        "D_technique": art_direction,
        "E_accuracy": RESTRICTIONS
        + " Reference photographs supplied are botanical evidence for identity and morphology.",
        "F_output": OUTPUT_RULES,
    }
    text = "\n\n".join(sections.values())
    return {
        "prompt_version": PROMPT_VERSION,
        "template": template,
        "art_direction": {
            "style_id": style_id,
            "style_version": configuration.style_version,
            "configuration_sha256": configuration.source_sha256,
        },
        "sections": sections,
        "prompt": text,
        "prompt_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
    }
