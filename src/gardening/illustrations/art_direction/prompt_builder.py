from __future__ import annotations

from gardening.illustrations.art_direction.botanical_subjects import (
    IllustrationSubject,
    SubjectKind,
    subject_text,
)
from gardening.illustrations.art_direction.colour_palettes import palette_text
from gardening.illustrations.art_direction.composition import composition_text
from gardening.illustrations.art_direction.field_journal import field_journal_text
from gardening.illustrations.art_direction.master_style import version_text
from gardening.illustrations.art_direction.negative_constraints import constraint_text
from gardening.illustrations.art_direction.style_validation import (
    StyleConfiguration,
    load_style_configuration,
)
from gardening.illustrations.art_direction.technical_illustrations import (
    subject_requirements,
)


def build_prompt(
    subject: IllustrationSubject,
    style_id: str = "edwardian-watercolour",
    *,
    configuration: StyleConfiguration | None = None,
) -> str:
    config = configuration or load_style_configuration()
    style = config.get_style(style_id)
    shared = config.shared
    print_settings = shared["print"]
    sections = [
            version_text(config),
            f"HISTORICAL STYLE: {style['label']} ({style['period']})",
            subject_text(subject),
            f"STYLE TREATMENT: {style['subject_treatment']}",
            f"ILLUSTRATION TECHNIQUE: {style['technique']}",
            f"HISTORICAL PIGMENT PALETTE: {palette_text(config, style)}",
            f"PAPER: {shared['paper']}",
            composition_text(config),
            f"SUBJECT-SPECIFIC REQUIREMENTS: {subject_requirements(SubjectKind(subject.kind))}",
            f"OUTPUT TARGET: {print_settings['width']} x {print_settings['height']} pixels, "
            f"portrait 2:3. {print_settings['dpi_metadata']} DPI is metadata only; "
            "do not imply added detail.",
            f"ACCURACY AND EXCLUSION RULES:\n{constraint_text(config)}",
    ]
    journal = field_journal_text(style_id)
    if journal:
        sections.append(journal)
    return "\n\n".join(sections)
