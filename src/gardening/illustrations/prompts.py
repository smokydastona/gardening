"""Structured, evidence-only prompt generation for botanical plates (sections A-F)."""

from __future__ import annotations

import hashlib

from gardening.illustrations.art_direction import (
    IllustrationSubject,
    SubjectKind,
    build_prompt as build_art_direction_prompt,
)
from gardening.illustrations.art_direction.style_validation import load_style_configuration
from gardening.illustrations.evidence import OPTIONAL_TRAITS, REQUIRED_TRAITS, template_for

PROMPT_VERSION = "3.0"

COMPOSITION = {
    "vegetable": "one whole plant at harvest-relevant stage, with the edible part drawn at the same scale as the plant, plus only documented leaf, flower or seed details",
    "herb": "one whole plant with its leaf form clearly shown, plus documented flower and seed details",
    "fruit": "a fruiting branch or whole plant showing documented foliage, flower and fruit together",
    "annual": "one whole flowering plant, upright, with a documented flower detail",
    "perennial": "one whole plant in its documented flowering habit, with a documented basal-leaf or crown detail",
    "bulb": "the whole plant above ground together with the documented bulb, corm or tuber below",
    "woody": "a representative flowering or fruiting branch and, only if documented, a leaf or bark detail; do not draw an entire mature tree unless documented",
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
    template = template_for(category, subcategory)
    morphology = [
        f"- {name.replace('_', ' ')}: {traits[name].strip()}"
        for name in (*REQUIRED_TRAITS, *OPTIONAL_TRAITS)
        if isinstance(traits.get(name), str) and traits[name].strip()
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
        },
        kind=SubjectKind.BOTANICAL_PLATE,
        uncertainty=traits.get("known_variation_or_uncertainty", ""),
    )
    art_direction = build_art_direction_prompt(
        subject, style_id, configuration=configuration
    )
    if has_style_reference:
        art_direction += (
            "\n\nSTYLE REFERENCE POLICY: the supplied style reference controls visual "
            "treatment only; it is never botanical evidence."
        )
    sections = {
        "A_subject_identity": (
            f"Subject: {evidence['display_name']}, accepted name {evidence['accepted_name']} "
            f"{evidence['taxonomic_authority']}; cultivar or group: "
            f"{evidence.get('cultivar_or_group') or 'not specified'}."
        ),
        "B_morphology": "Verified morphology (draw nothing beyond this):\n" + "\n".join(morphology),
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
