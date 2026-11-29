# Illustration art direction

The evidence-gated generator uses a versioned, configuration-driven art direction system.
Its purpose is to control appearance, not to supply botanical knowledge or approve output.

## Available styles

| ID | Character |
|---|---|
| `edwardian-watercolour` | Fine graphite and ink with restrained transparent watercolour |
| `victorian-engraving` | Precise engraved linework, cross-hatching and restrained hand-colour |
| `edwardian-field-journal` | Observational graphite/ink with light watercolour and field-sketch character |

The shared paper description, named pigment palette, composition, print target, exclusions,
style techniques and version are in
[`styles.json`](../src/gardening/illustrations/art_direction/styles.json). The file is
packaged with the Python distribution. Validation rejects malformed style identifiers,
palettes and non-2:3 print dimensions. Prompt output records the style version and exact
configuration SHA-256; generated candidate sidecars retain that metadata.

## Use

Preview an evidence-complete plant prompt without making a provider request:

```sh
gardening illustrations prompt ARUGULA --style edwardian-watercolour
gardening illustrations prompt ARUGULA --style victorian-engraving
gardening illustrations prompt ARUGULA --style edwardian-field-journal
```

Generate pending candidates (never approved or published automatically):

```sh
gardening illustrations batch --provider gemini --plant ARUGULA \
  --count 2 --style edwardian-watercolour
```

OpenAI and Gemini require their corresponding API keys in the process environment.
ComfyUI requires a local or trusted server, a workflow API JSON file and a workflow
configured to load each reference using `__REFERENCE_1__` through
`__REFERENCE_N__` placeholders:

```sh
gardening illustrations batch --provider comfyui \
  --workflow /path/to/workflow_api.json \
  --comfyui-server http://127.0.0.1:8188 \
  --plant ARUGULA --style victorian-engraving --count 1
```

The workflow must include `__PROMPT__`, `__SEED__`, `__WIDTH__` and `__HEIGHT__`. Set
width/height in the workflow's latent/image-size inputs with the last two placeholders;
CLI `--size` must be a portrait 2:3 `WIDTHxHEIGHT` value within the supported bounds.
ComfyUI reference photographs are uploaded into a unique `gardening/` input subfolder and
supplied to the workflow; they are not deleted automatically by this tool. Use a trusted
endpoint and follow its retention policy. A workflow with missing, extra or
non-consecutive reference placeholders is rejected instead of silently generating without
evidence images.

Passing `--style-reference /path/to/plate.png` requires an adjacent
`plate.png.style.json` rights record. It is hash-bound to the image and must record the
creator, license, permission basis, reviewer/date, `ai_input_permitted: true`, and
`visual_scope: "style-only"`. This is a human rights attestation, not an automated license
determination. Candidate sidecars record the image and rights-manifest hashes plus the
rights summary; the original style image is not copied into the candidate folder.

The manifest shape is:

```json
{
  "schema_version": 1,
  "file": "plate.png",
  "image_sha256": "<sha256 of plate.png>",
  "creator": "Creator or rights holder",
  "source_url": "https://example.org/source (optional for original/owner-created work)",
  "license": "Exact license or permission",
  "permission_basis": "Why this use is permitted",
  "rights_verified_by": "Reviewer",
  "rights_verified_at": "2026-01-01",
  "ai_input_permitted": true,
  "visual_scope": "style-only"
}
```

Obtain the digest with `sha256sum plate.png`; do not copy the example identity or claim
without actually verifying the reference's rights.

Create separate refined or enlarged candidates from an existing pending candidate:

```sh
gardening illustrations refine ARUGULA original-candidate refined-candidate \
  --provider comfyui --workflow /path/to/edit-workflow.json \
  --instructions "Improve the contrast of the documented leaf venation only."

gardening illustrations upscale ARUGULA refined-candidate enlarged-candidate \
  --provider comfyui --workflow /path/to/upscale-workflow.json
```

Processing uses the source candidate as reference 1 and then the original evidence
photographs. The workflow must expose placeholders for every supplied image. Refinement
requires explicit instructions; upscaling fails unless the returned PNG is larger in both
dimensions. Both operations preserve the parent file, write a new pending candidate, and
record source/output hashes, provider parameters, workflow hash where applicable, prompt,
and operation history. A larger image is not proof of added detail, improved quality or
botanical correctness.

## Accuracy boundary

The generation path is gated by the existing human-reviewed taxon, diagnostic traits,
two-source, licensed-reference evidence record. Only recorded diagnostic traits are passed
as morphology. Explicit uncertainty remains separate and is not repeated as a morphology
claim. Subject-kind requirements prohibit unsupported details, stages, diagnoses and
measurements. The prompt says style references guide appearance only; reference plates
cannot establish anatomy.

The current evidence schema is not a full feature-by-feature anatomy dossier. Missing
morphology must remain omitted and requires independent review. Image-provider output,
prompt reproducibility, automated quality metrics and configuration hashes do not
constitute botanical verification. All images stay in `pending_review` until the existing
hash-bound human approval process is completed.

## Components

The art-direction package separates subject/evidence formatting, historical style,
palette, composition, technical subject requirements, field-journal treatment, typography
constraints, negative constraints and configuration validation. The tests exercise all
three styles, deterministic prompts, invalid configuration/style input, the CLI and
candidate metadata without contacting image services.

The configuration defines a 1536 × 2304 portrait target and 300-DPI metadata. DPI is
metadata only. Providers may return a different native size; the measured dimensions and
print-target result are recorded by automated inspection. No resampling or upscaling is
implied by the prompt.

The deterministic educational-figure renderer uses the same configured paper, sepia ink,
ochre accent and style version:

```sh
gardening figures render --style edwardian-watercolour
```

Its own layout remains vector-like and deterministic rather than imitating a botanical
painting. It emits 300-DPI PNG metadata and records the selected configuration hash;
rendering does not mark its sources complete or approve the figure.

## Reference library

`plant_illustrations/manifests/historical_reference_library.json` holds one rights record per
historical style/composition/colour/paper reference (source URL, creator, publication, date, status,
licence, AI-input permission, download date, SHA-256, purpose). It is currently empty: nothing has
been acquired because no network was available and nothing may be added without verified rights.
Style references never serve as anatomy evidence. All text is typeset separately; generated lettering
is detected by OCR and rejected. The three styles and their configuration hash are unchanged.

### Acquiring historical references (workflow, because the build sandbox has no network)

Run the manual **Acquire Historical Style References** workflow. It searches the British Library
public-domain book-image index (CC0 dataset) on a hosted runner, downloads unmodified images and
commits them as *unverified* candidates under `historical_style_references/_unverified/` with a
candidate manifest (`manifests/historical_reference_candidates.json`). The publish job re-verifies
hashes and refuses verification claims. A person then checks rights and subject and runs
`gardening illustrations references promote-historical ID --verified-by "Name"`, which is the only
path into the verified library. The creator is often unrecorded in the index and is stated as such.
The workflow's first live run is untested; the code is covered by mocked tests only.
