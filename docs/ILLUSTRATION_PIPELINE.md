# Illustration production pipeline and style guide

Generated images are **candidates**. Approval is a separate human action bound to the exact
image bytes and evidence snapshot; nothing in this pipeline sets it.

## Stages

| Stage | Command / module | Output |
|---|---|---|
| 1 Evidence validation | `evidence.py` (human-verified taxon, traits, ≥2 source hosts, ≥2 distinct licensed photos with `ai_input_permitted: true`) | `EVIDENCE_INCOMPLETE` blocks generation |
| 2 Composition and art direction | `prompts.py` category templates + `art_direction/styles.json` | reproducible prompt, style ID/version/configuration hash in sidecar |
| 3 Generation | `gardening illustrations batch` | `plant_illustrations/pending_review/<KEY>/*.png` + `.json` |
| 4 Screening | `quality.inspect_image` (also `gardening illustrations inspect`) | dimensions, sharpness, margins, paper tone, near-duplicates |
| 5 Botanical comparison | `quality.comparison_sheet` + human reviewer | side-by-side sheet; **no automated botanical judge exists yet** |
| 6 Refinement / upscaling | `gardening illustrations refine` / `upscale` | separate pending candidates with source/output hashes and processing history |
| 7 Annotation | `gardening illustrations annotate MASTER SPEC OUT` | separate annotated PNG; master untouched |
| 8–9 Review / approval | `gardening illustrations reject`, `generate_illustrations.py approve` | approved PNG + hash-bound sidecar |

Status ladder (`gardening illustrations library`, written to
`reports/ILLUSTRATION_LIBRARY_STATUS.csv`): `EVIDENCE_INCOMPLETE`, `READY_FOR_GENERATION`,
`BOTANICAL_REVIEW_REQUIRED`, `APPROVED` (sidecar invalid), `PUBLICATION_ELIGIBLE`.

## Providers

`gardening illustrations providers` lists the registry. Model IDs and limits were taken from
provider documentation and the OpenAI SDK model enumeration fetched through the research relay
(`research_evidence/relay/20261129T004144Z-41d8f4f1`, 2026-11-29). Requests the model cannot
honour (unknown/deprecated model, unsupported size or reference count) fail rather than
degrade. Default sizes are 1536×2304 for OpenAI and ComfyUI and the Gemini `2K` tier; the
real pixel size is measured and recorded, and `meets_print_target` is false for anything
smaller. Initial generation does not upscale. Keys come only from `OPENAI_API_KEY` /
`GEMINI_API_KEY` and are redacted from errors. ComfyUI needs an API workflow JSON containing
`__PROMPT__`, `__SEED__`, `__WIDTH__`, `__HEIGHT__`, and consecutive `__REFERENCE_N__`
placeholders for every supplied image. `--size` is enforced as portrait 2:3, and the
dimensions are substituted into the workflow. References are uploaded to a unique input
subfolder and are not deleted by the tool. Only loopback HTTP or HTTPS endpoints are
allowed. Recommended hosted defaults are documented capabilities, not a measured ranking.

## Art direction

The default style is `edwardian-watercolour`; `victorian-engraving` and
`edwardian-field-journal` are also available. Shared palette, paper, composition,
dimensions, exclusions, style-specific techniques and versioning live in the packaged
`src/gardening/illustrations/art_direction/styles.json` configuration. The prompt API
validates the configuration before use, and every candidate sidecar records the selected
style, style version and configuration SHA-256. See
[ILLUSTRATION_ART_DIRECTION.md](ILLUSTRATION_ART_DIRECTION.md) for exact commands and
limits.

The prompt generator only passes morphology present in the eligible evidence record.
Style exemplars affect presentation, never botanical evidence. Rendered prompts and
successful image generation do not verify anatomy. Any labels or annotations are handled
separately and remain pending review.

## Educational figures

`gardening figures render` draws technical diagrams deterministically from
`educational_figures/diagrams/specs/*.json`. Output lands in `educational_figures/diagrams/`
as `candidate-pending-review`; `sources_complete` is true only when sources are listed.
Rendered diagrams use the shared historical paper/ink/accent palette, style configuration
version and 300-DPI metadata. Select a treatment with `--style`; figures still require
source-backed review and are never approved by rendering. The original 36 concept figures
and their manifest are unchanged and remain unapproved.

## Tests

Provider calls are mocked in `tests/unit/test_image_generation_system.py`; CI never spends API
credits. Hosted generation runs only from the manually dispatched *Generate Illustration
Candidates* workflow (dry-run by default). ComfyUI requires a self-hosted endpoint and an
API-format workflow; no GPU-backed run is claimed by this documentation.
