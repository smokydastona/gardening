# Illustration optimisation report

## Result in one paragraph

The illustration system was extended (not replaced) with a stricter evidence-gated pipeline,
a model/workflow manifest gate, reference acquisition with a rights review queue, expanded
mechanical checks, audits, a benchmark harness and hardened GitHub Actions. All 196 tests pass,
but only with mocked providers. **No live generation, GPU run, checkpoint download or network
acquisition occurred** (sandbox had no network, GPU, checkpoint or API keys). **All 137 plants
remain `EVIDENCE_INCOMPLETE`, so none is eligible for generation; no artwork is approved; no
benchmark score exists.** Registry (137 plants) and the 36 figure concepts are untouched;
`SOURCE_SHA256SUMS.txt` is unchanged.

## Baseline audit findings

| Area | Finding | Action |
|---|---|---|
| Existing | Providers, evidence gate, prompts, quality, hash-bound approval, 3 styles, 124 tests | Kept |
| Broken | `providers.recommended("comfyui")` raised KeyError (batch without `--model` crashed) | Fixed |
| Broken | ComfyUI seeds random; candidate names ignored workflow/prompt/evidence/reference changes (stale skips) | Deterministic seeds, input fingerprint in name, logged SKIP/REGENERATE reasons |
| Incomplete | Review checklist lacked identity / overall suitability | Added, enforced in gate and legacy approve |
| Incomplete | No model manifest, no mechanical OCR/noise/blockiness/DPI/alpha checks | Added |
| Incomplete | Upscale/refine gave no native-vs-interpolated warning | Provenance fields added |
| Security | Gemini workflow: secrets + write + persisted credentials in one job; unpinned actions; arbitrary workflow path | Split generate/publish, SHA pins, path restriction, artifact guard |
| Library | 70 loose unreviewed PNGs; 9 match no plant; 6 names with spaces; 2 byte-identical pairs | Reported in `ILLUSTRATION_LIBRARY_AUDIT.*`; nothing deleted |
| Redundant | `generate_illustrations.py` legacy approver overlaps the package gate | Kept, aligned checklist |

## Implementation summary

See `ILLUSTRATION_IMPLEMENTATION_STATUS.csv` for per-requirement status. New modules:
`model_manifest`, `acquisition`, `reference_library`, `audit`, `benchmark`, `artifact_guard`;
new workflows: validate-botanical-evidence, generate-botanical-illustrations,
audit-illustration-candidates, audit-illustration-library; ComfyUI and Gemini workflows reworked.

## Outstanding external dependencies

1. Human botanical verification of taxa, morphology and ≥2 independent sources per plant (blocks all generation).
2. Rights-verified reference photographs (network + human identity/licence review).
3. Self-hosted GPU runner, `illustration-gpu` environment, `illustration-gpu-trusted` runner group, `COMFYUI_SERVER` variable.
4. A licence-reviewed checkpoint/VAE (hash + licence recorded in `comfyui/model_manifest.json`); placeholder is intentionally unusable.
5. Historical style references with individual rights records (library empty).
6. Qualified human review of every candidate; benchmark scores entered by reviewers.
7. Repository admin settings (branch protection, environment reviewers).

## Limitations and honest caveats

* Art-direction text for the three styles was not rewritten; its fidelity is unvalidated against output.
* OCR/blockiness/noise are heuristics with false positives and negatives; none measures botanical accuracy.
* Workflow YAML is parse/lint-tested only, never executed on GitHub.
* Commons adapter is tested against mocked responses only.
* Executed once on GitHub (success): historical acquisition, metadata fetch, catalogue, evidence audit. Link check examined 0 URLs (no sourced dossiers).
* Validate Botanical Evidence push runs are `action_required` (approval gate); unresolved.
* Reference conditioning is still a 2-reference latent blend; IP-Adapter/ControlNet not implemented.
