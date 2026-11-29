# Illustration system implementation report

## Implemented

- Versioned modular art direction for Edwardian watercolour, Victorian engraving and
  Edwardian field-journal treatments; the primary CLI, legacy generator and educational
  figure renderer share the validated style configuration.
- Deterministic prompt construction from existing eligible evidence, subject-specific
  restrictions, explicit uncertainty, palette/composition/output constraints and recorded
  style configuration hashes.
- Hash-bound style-reference rights manifests that require AI-input permission and
  distinguish style conditioning from botanical evidence.
- ComfyUI API workflow integration with prompt, seed, size and indexed reference-image
  inputs; endpoint checks require loopback HTTP or HTTPS. Reference images are uploaded
  into unique ComfyUI input subfolders and are not automatically deleted.
- Multiple candidate generation and resume behavior; separate refinement/upscaling
  candidates preserve parents and record prompt, source/output hashes, provider settings
  and processing history.
- Mechanical image inspection, JSON report output, candidate/reference comparison sheets,
  human-review scoring support and the existing no-auto-approval boundary.
- A manually dispatched hosted provider workflow and a self-hosted ComfyUI workflow. The
  latter requires an administrator-managed runner group restricted to the workflow on
  `main`, plus a main-only protected environment. Its generation job is read-only; a
  separate hosted job is the only job with `contents: write` and stages only pending
  candidate/report paths (GitHub's token permission itself is repository-wide).
- Updated setup, use, review, quality, provider and workflow documentation.

## Verification completed

- Full repository test suite: **124 passed**.
- ComfyUI API upload/workflow behavior, candidate transformations, style rights validation,
  prompt determinism and educational-figure styling are covered by mocked/unit tests.
- Both modified GitHub Actions workflow files parse as YAML.
- `git diff --check` passes.

No live provider call, ComfyUI server/GPU run, GitHub Actions run, generated botanical
artwork or human botanical approval is claimed.

## Remaining external gates and limitations

- The repository's illustration status report records 137 plant records as
  `EVIDENCE_INCOMPLETE`. Until accepted taxa, sourced traits and licensed reference
  photographs are independently verified, those plants cannot pass generation gates.
- Provider credentials, usage terms and output rights must be reviewed by the operator.
  The model registry describes capabilities but is not a license audit or measured
  quality ranking. No open-weight checkpoint is preselected or bundled.
- The self-hosted workflow is safe to enable only after administrators configure
  `illustration-gpu-trusted` to allow this exact workflow on `main` and protect the
  `illustration-gpu` environment with `main`-only deployment rules and human approval.
  Those GitHub settings cannot be provisioned by repository files.
- A curated image library for master style, paper, linework, composition and typography
  references has not been supplied. User-provided style images are now rights-manifest
  checked; no historical image has been copied or represented as cleared.
- No comparative provider benchmark or publication-ready art sample exists. Refinement
  and upscaling require an operator-configured provider/workflow and human review;
  upscaling only enforces larger pixel dimensions and does not guarantee added detail.
- Review of botanical accuracy, illustration completeness, style fidelity and final
  publication suitability remains a qualified human responsibility.
