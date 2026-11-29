from gardening.illustrations.art_direction.botanical_subjects import SubjectKind


_REQUIREMENTS = {
    SubjectKind.BOTANICAL_PLATE: (
        "Depict one principal specimen; include secondary diagnostic views only when "
        "each view is supported by the reviewed evidence."
    ),
    SubjectKind.ANATOMY: (
        "Show only the anatomical parts named in reviewed evidence; do not complete "
        "missing structures or invent internal detail."
    ),
    SubjectKind.ROOT_SYSTEM: (
        "Show root form and soil relationship only to the extent described in reviewed "
        "evidence; do not infer unseen roots."
    ),
    SubjectKind.SEED_AND_GERMINATION: (
        "Show only documented seed and germination stages; do not invent a sequence "
        "or imply timing not supplied by evidence."
    ),
    SubjectKind.GROWTH_STAGES: (
        "Show only supplied, evidence-supported stages, keeping the same taxon and "
        "morphology consistent across views."
    ),
    SubjectKind.DISEASE_OR_PEST: (
        "Depict only the identified organism and documented symptoms; do not diagnose "
        "or imply causation beyond the supplied evidence."
    ),
    SubjectKind.GARDEN_DESIGN: (
        "Treat supplied dimensions, plant identities, and site conditions as constraints; "
        "do not add undocumented species or claim local suitability."
    ),
    SubjectKind.HORTICULTURAL_INSTRUCTION: (
        "Show only the supplied horticultural action and tools; do not add unsourced "
        "timing, measurements, or outcomes."
    ),
    SubjectKind.FIELD_JOURNAL: (
        "Keep the treatment observational and limited to supplied evidence; reserve "
        "handwritten notes for separate typesetting."
    ),
    SubjectKind.EDUCATIONAL_DIAGRAM: (
        "Use a clear instructional arrangement, but do not add labels or structures "
        "that are absent from the evidence."
    ),
}


def subject_requirements(kind: SubjectKind) -> str:
    return _REQUIREMENTS[kind]
