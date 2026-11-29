# Illustration system audit

## Implemented pipeline

- The primary `gardening illustrations batch` path and legacy
  `generate_illustrations.py generate` path use the shared, versioned art-direction
  configuration. Styles available are `edwardian-watercolour`,
  `victorian-engraving` and `edwardian-field-journal`.
- Prompt composition is split into subject/evidence, historical treatment, palette,
  composition, technical subject requirements, field-journal treatment, typography and
  negative constraints. Candidate metadata records the style ID, configuration version
  and SHA-256.
- Generation remains gated by human-reviewed taxon and evidence records. Candidate
  approval remains a separate hash-bound human operation.
- The ComfyUI adapter accepts a user-supplied API workflow with prompt, seed and indexed
  reference-image placeholders. It uploads reference images into unique input subfolders,
  records workflow identity and seed, and rejects workflows that omit supplied references.
  Its adapter behavior is mock-tested; a live ComfyUI/GPU run is not demonstrated.
- Refinement and upscaling create separate pending candidates, preserve parent files, and
  record source/output hashes, instructions, provider parameters and processing history.
  Upscaling verifies a larger pixel size only; it cannot establish added detail.
- Mechanical image inspection and candidate/reference contact sheets are available. They
  do not infer botanical correctness or approve images.
- Deterministic educational figures use the shared configured paper, sepia/ochre palette
  and configuration provenance while retaining their separate diagram layout.
- Hosted candidate generation and self-hosted ComfyUI Actions workflows are manual
  dispatches with pending-only output. Neither workflow approves or publishes art.

## Evidence and safety boundaries

The evidence schema requires human taxonomy verification, diagnostic traits, two distinct
source hosts and distinct reference photographs whose recorded permissions allow AI input.
Style exemplars are explicitly presentation references, never botanical evidence. The
current morphology record is not a complete feature-by-feature anatomy dossier; any
undocumented plant structures must be omitted and independently reviewed.

No automatic botanical approval, candidate publication or fallback to an unrequested
provider/model is implemented. No generated sample artwork is included or claimed.

## Outstanding external validation

The project’s latest illustration status report records all 137 plant records as
`EVIDENCE_INCOMPLETE`. No OpenAI or Gemini credentials, live ComfyUI endpoint, GPU-backed
run, verified model/license audit, or qualified botanical image review was available for
this implementation. Therefore no model benchmark, image-quality ranking, or
publication-ready artwork is claimed.

The project has no curated, independently rights-verified image library for master style,
paper, linework and composition references; current style direction is represented by
versioned text and palette data. This remains an explicit follow-up gap, not a completed
deliverable.
