# Illustration production pipeline and style guide

Generated images are **candidates**. Approval is a separate human action bound to the exact
image bytes and evidence snapshot; nothing in this pipeline sets it.

## Stages

| Stage | Command / module | Output |
|---|---|---|
| 1 Evidence validation | `evidence.py` (risk-based Tier 1/2 assessment with claim citations and rights checks, or the legacy human-reviewed schema) | Tier 3 / unresolved rights block generation |
| 2 Composition and art direction | `prompts.py` category templates + `art_direction/styles.json` | reproducible prompt, style ID/version/configuration hash in sidecar |
| 3 Generation | `gardening illustrations batch` | `plant_illustrations/pending_review/<KEY>/*.png` + `.json` |
| 4 Screening | `quality.inspect_image` (also `gardening illustrations inspect`) | dimensions, sharpness, margins, paper tone, near-duplicates |
| 5 Botanical comparison | `quality.comparison_sheet` + human reviewer | side-by-side sheet; the assessor validates cited provenance and claims, not botanical meaning |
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

The prompt generator only passes supported morphology from an eligible evidence record;
unsupported or inapplicable details are omitted.
Style exemplars affect presentation, never botanical evidence. Rendered prompts and
successful image generation do not verify anatomy. Any labels or annotations are handled
separately and remain pending review.

## Educational figures

The 36 concept-specific technical diagram candidates are specified in
`educational_figures/diagrams/specs/production_specs.json`. `gardening figures render`
renders them deterministically into `educational_figures/diagrams/`; the publication-asset
build renders the same specs into `educational_figures/` and refreshes the stable manifest.
Each candidate has a SHA-256 sidecar, 2400 × 1600 PNG master, 300-DPI metadata, alt text,
chapter location and structured source references.

Source URLs currently have search-result-only support because direct source-page fetches
failed in this environment. A listed URL does not make `sources_complete` true:
source completeness requires page-level review, and no render or automated check approves
a figure. `build_publications.py` creates the separate
`../publications/review/Errington_Educational_Figure_Review.pdf`; it is not included in the five-volume reader
edition. The reader-facing figure collection continues to withhold candidate artwork until
source-backed scientific review and hash-bound human approval are recorded. See
[figure production and review](FIGURE_PRODUCTION.md).

## Tests

Provider calls are mocked in `tests/unit/test_image_generation_system.py`; CI never spends API
credits. Hosted generation runs only from the manually dispatched *Generate Illustration
Candidates* workflow (dry-run by default). ComfyUI requires a self-hosted endpoint and an
API-format workflow; no GPU-backed run is claimed by this documentation.

## Optimisation layer (v4 prompt engine)

Commands (all offline-testable; see `tests/unit/test_illustration_optimization.py`):

```
gardening illustrations validate-evidence [--require-eligible]   # reports/BOTANICAL_EVIDENCE_VALIDATION.*
gardening illustrations references validate                      # rights/hash check of the style-reference library
gardening illustrations references acquire "QUERY" --plant KEY --view leaf   # Wikimedia Commons; needs network
gardening illustrations batch --dry-run --provider comfyui --workflow comfyui/workflows/botanical_sdxl_img2img_2ref_v1.json --model-manifest comfyui/model_manifest.json
gardening illustrations audit-candidates [--ocr] [--strict]      # mechanical checks, contact sheets, never approves
gardening illustrations audit-library                            # inventory, duplicates, naming, approval hashes
gardening illustrations benchmark                                # reports/ILLUSTRATION_GENERATION_BENCHMARK.*
gardening illustrations verify-artifact DIR                      # publish-job guard for transferred artifacts
```

* Seeds are derived deterministically; candidate names include a workflow hash and an input
  fingerprint (prompt, evidence, references, model, style), so changed inputs regenerate and
  unchanged inputs are skipped with a logged reason.
* Masters are normalised to 300-DPI PNG without changing pixels.
* Acquired reference photographs are never auto-verified: they enter
  `plant_illustrations/manifests/reference_review_queue.json` as `verified_reference: false`;
  only public-domain/CC0 is marked AI-input permitted, CC-BY/SA stays `unverified`, NC/ND is refused.
* Current status: all 137 checked-in dossiers remain on the legacy schema and fail the
  evidence gate. New Tier 1/2 dossiers may pass deterministic assessment without blanket
  research approval; unresolved issues enter the targeted review queue, and final artwork
  still requires independent human botanical comparison, art-direction and rights approval.
  The historical style-reference library is empty pending
  rights-verified acquisition. No live generation, GPU run or network acquisition has been tested.
* `python -m gardening.illustrations.historical_label_audit` OCR-screens the 70 hash-checked
  historical plates and writes `reports/historical_review/HISTORICAL_LABEL_OCR.json` and a
  contact sheet of possible cross-plant labels. Matching uses filenames as unverified leads,
  not taxonomic evidence; OCR may miss labels or produce false positives. It does not change
  any identity, rights, or approval decision. It requires the optional RapidOCR package.
* Reference commands: `references catalogue | search | export`, `references acquire-historical | promote-historical | verify-historical`; `validate-evidence --check-links` also writes `reports/BOTANICAL_EVIDENCE_VALIDATION.json` and the source-link report (0 URLs checked today because no dossier has sources).

## Single-plant pilot (Pacific bleeding heart, `plant-bleeding-heart`)
`gardening illustrations pilot preflight | draft | prompt | run | review-package`. Preflight accepts either the legacy named-human evidence workflow or a passing automated Tier 1/2 dossier. Both require supported core morphology, exact source snapshots, verified photo identity and rights, and cleared model terms. `draft` records an UNVERIFIED GBIF lookup and queues Commons photographs; it never fills the dossier. `run` builds prompts only from supported morphology, generates candidates and writes `plant_illustrations/pilot/BLEEDING_HEART/REVIEW_PACKAGE.md`, a per-feature checklist with blank verdicts. Nothing is approved automatically; the acceptance test is whether a knowledgeable reviewer can match every depicted feature to the evidence. Current state: STOPPED at preflight (see `plant_illustrations/pilot/BLEEDING_HEART/PREFLIGHT.md`).
