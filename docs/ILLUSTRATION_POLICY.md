# Illustration policy

Only hash-bound, human-reviewed sidecars in `human-reviewed-approved` status may enter a
publication. Filename presence is not approval.

The main checkout must contain every approved asset. The separate `illustration-assets` branch
is not a runtime dependency and must not be fetched by the publication build.

Generated, annotated, imported, and existing plates remain pending until identity, botanical
accuracy, provenance, license, reviewer, date, and notes are all recorded.

Prompt wording for candidate generation lives in
[ILLUSTRATION_STYLE_SCRIPT.md](ILLUSTRATION_STYLE_SCRIPT.md); the machine-readable style
configuration and reproducible prompt metadata are documented in
[ILLUSTRATION_ART_DIRECTION.md](ILLUSTRATION_ART_DIRECTION.md).

Candidate prompts and automated image checks never establish botanical correctness.
The human reviewer must compare the exact image bytes against the recorded evidence and
confirm identity, visible structures, reference fidelity, style, rights and annotations.
Approval remains hash-bound and separate from generation, annotation, refinement or
workflow execution.

## Review checklist (v2)

Approval requires `identity`, `style`, `overall_suitability` and `art_direction_standard` = pass, `growth_habit` and `leaves`
= pass, and every other organ pass or not-depicted. Any critical error rejects regardless of score.
Approval is bound to image SHA-256 and evidence snapshot; changing either invalidates it.
Reference photographs acquired by tooling are unverified until a human confirms identity and rights.
The standard check requires human review against the full [mandatory art direction](ILLUSTRATION_ART_DIRECTION.md),
including print-size quality and rights; old sidecars lacking it must be re-reviewed.
