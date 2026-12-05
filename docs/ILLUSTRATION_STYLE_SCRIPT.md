# Illustration style script

The [mandatory illustration standard](ILLUSTRATION_ART_DIRECTION.md) governs all artwork.
The machine-readable prompt configuration is
[`src/gardening/illustrations/art_direction/styles.json`](../src/gardening/illustrations/art_direction/styles.json).
Prompt composition is modular; the config controls shared paper, palette, composition,
print dimensions, exclusions and the available historical treatments. It does not replace
the standard or its human review requirements.
The deterministic educational-figure renderer shares its paper, ink, accent and
configuration version while retaining its technical diagram layout.

## Select a treatment

- `edwardian-watercolour`: transparent watercolour washes, graphite construction and fine
  ink outlines.
- `victorian-engraving`: controlled engraved contours and cross-hatching, with restrained
  evidence-supported hand-colour.
- `edwardian-field-journal`: observational graphite/ink and light watercolour; generated
  faux handwriting and notes are excluded.

The CLI default is `edwardian-watercolour`. Preview the exact prompt before a generation
request:

```sh
gardening illustrations prompt ARUGULA --style edwardian-watercolour
```

See [ILLUSTRATION_ART_DIRECTION.md](ILLUSTRATION_ART_DIRECTION.md) for all style IDs,
candidate-generation commands and configuration validation.

## Evidence and publication rules

The style configuration changes appearance only. The prompt takes accepted botanical
identity and morphology from an eligible evidence record and excludes unsupported
structures and stages. A style-reference image is never botanical evidence. Local
category templates add plant-specific composition constraints; the art-direction prompt
also includes subject-kind safeguards for anatomy, roots, seeds, growth stages,
disease/pest depictions and instructional figures.

Do not ask the image model to supply labels, captions, scale bars or other lettering.
Editorial annotation is a separate, evidence-supported operation. Generated artwork and
annotations remain pending until human botanical review and existing hash-bound approval.
