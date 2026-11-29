# Illustration production pipeline and style guide

Generated images are **candidates**. Approval is a separate human action bound to the exact
image bytes and evidence snapshot; nothing in this pipeline sets it.

## Stages

| Stage | Command / module | Output |
|---|---|---|
| 1 Evidence validation | `evidence.py` (human-verified taxon, traits, ≥2 source hosts, ≥2 distinct licensed photos with `ai_input_permitted: true`) | `EVIDENCE_INCOMPLETE` blocks generation |
| 2 Composition plan | `prompts.py` category templates | structured sections A–F in the sidecar |
| 3 Generation | `gardening illustrations batch` | `plant_illustrations/pending_review/<KEY>/*.png` + `.json` |
| 4 Screening | `quality.inspect_image` (also `gardening illustrations inspect`) | dimensions, sharpness, margins, paper tone, near-duplicates |
| 5 Botanical comparison | `quality.comparison_sheet` + human reviewer | side-by-side sheet; **no automated botanical judge exists yet** |
| 6 Refinement | not automated; `editing_history`/`upscaling_history` sidecar fields reserved | |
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
degrade. Default size is 1536×2304 (OpenAI custom size, within documented constraints) or the
Gemini `2K` tier; the real pixel size is measured and recorded, and `meets_print_target` is
false for anything smaller. No upscaling is applied. Keys come only from `OPENAI_API_KEY` /
`GEMINI_API_KEY` and are redacted from errors. ComfyUI needs a workflow JSON containing
`__PROMPT__` (and optionally `"__SEED__"`). Recommended defaults are documented capabilities,
not a measured ranking.

## Style guide (all categories)

Portrait 2:3; warm ivory paper (~RGB 240,230,210); graphite construction, fine ink line,
transparent watercolour, light cross-hatching; clear margins; no text from the image model.
Category compositions (vegetable, herb, fruit, annual, perennial, bulb, woody, native,
climber, ornamental) differ in what is drawn but share paper, ink, line weight and margins.
Typography is added by `annotate.py` in the project handwriting fonts (Indie Flower title,
Architects Daughter names, Reenie Beanie callouts). Scale bars require a recorded evidence
source. Handwritten notes are editorial design, not historical annotation.

## Educational figures

`gardening figures render` draws technical diagrams deterministically from
`educational_figures/diagrams/specs/*.json`. Output lands in `educational_figures/diagrams/`
as `candidate-pending-review`; `sources_complete` is true only when sources are listed. The
original 36 concept figures and their manifest are unchanged and remain unapproved.

## Tests

Provider calls are mocked in `tests/unit/test_image_generation_system.py`; CI never spends API
credits. Generation runs only from the manually dispatched *Generate Illustration Candidates*
workflow (dry-run by default).
