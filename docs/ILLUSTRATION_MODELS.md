# Illustration model and provider policy

The image provider layer is optional. Ordinary tests and publication builds do not call
hosted models. Registered provider identifiers, documented capabilities and source URLs
are maintained in `src/gardening/illustrations/providers.py` and printed with:

```sh
gardening illustrations providers
```

Capability records are snapshots, not endorsements or a measured quality ranking. Check
the current provider documentation, account availability, data-use terms, cost, rate
limits and output rights before a generation run. A registry entry is not a license grant.
No open-weight model or checkpoint license has been approved globally by this project;
local users must review the exact weights, components, code and training-data terms they
install.

## Hosted options

- **OpenAI**: set `OPENAI_API_KEY` in the job or local process environment. The generator
  uses the selected registered model and does not silently substitute a different model.
- **Gemini**: set `GEMINI_API_KEY`. Use a model listed by the provider registry and check
  current terms before sending licensed reference photographs.
- **ComfyUI**: set up the ComfyUI server, model and API-format workflow separately.
  Configure `COMFYUI_SERVER` or pass `--comfyui-server`; default is loopback
  `http://127.0.0.1:8188`. Workflow requirements and reference handling are in
  [ILLUSTRATION_ART_DIRECTION.md](ILLUSTRATION_ART_DIRECTION.md).

Keys are never stored in the repository or candidate sidecars. Provider errors redact
known key patterns. Do not send reference images to a hosted service unless the evidence
record's rights allow the intended AI processing and publication use.

## Local generation

ComfyUI is the supported self-hostable integration. Model downloads, CUDA/PyTorch setup,
workflow construction and each model's license remain the operator's responsibility.
The repository does not bundle model weights or claim that a GPU is available. The
ComfyUI adapter is covered with mocked API/workflow tests; it has not been demonstrated
against a live ComfyUI server in this environment.

Use the manually dispatched self-hosted workflow only after the runner has a working
ComfyUI server, the configured workflow file and a model-specific license review. No
benchmark is claimed until comparable candidates have been generated and assessed by
human botanical reviewers.

`gardening illustrations benchmark` checks that each pending candidate matches its sidecar,
and reports a candidate-set SHA-256 binding the image and sidecar bytes, plus the evidence
hash used by the group. Runs with different evidence hashes are reported separately.
Record scores in `plant_illustrations/reports/benchmark_scores.csv`
with `plant_id`, `run_group`, `candidate_set_sha256`, `reviewer`, `reviewed_at_utc` (UTC),
and the score columns listed in `src/gardening/illustrations/benchmark.py`. Copy the
candidate-set hash from the benchmark report after preparing the candidate set. Missing
reviewer details or a changed candidate set make the recorded scores stale or invalid;
they are not reported as human scores. A changed set requires a new review. Compare
providers only when their evidence hashes and briefs are genuinely comparable; grouping
or a hash alone does not establish fair comparisons, botanical accuracy, rights, or approval.
The benchmark does not validate the expertise or identity of the named reviewer.

## Model manifest and ComfyUI gate

`comfyui/model_manifest.json` lists every permitted checkpoint, VAE, LoRA and custom node with
exact version, SHA-256, weights licence, licence-verified flag and AI-illustration-use flag, plus the
registered workflow names and hashes. Before any network call the adapter rejects a workflow that
uses an unlisted node class, an unregistered/modified workflow, or any model that is not fully
verified. `verify_model_files` hashes weights on disk (`--models-dir`).

The supplied `botanical_sdxl_img2img_2ref_v1.json` is a core-nodes-only SDXL img2img workflow
blending two reference latents. Its checkpoint entry is a deliberately unverified placeholder:
a maintainer must pin a real checkpoint, record its hash and licence review, and only then set the
verified flags. IP-Adapter, ControlNet and FLUX options need separately reviewed custom nodes and
weights and are not enabled. No model has been evaluated; no benchmark result exists.

### Current checkpoint record

`sd_xl_base_1.0.safetensors` (Stability AI SDXL base 1.0, Open RAIL++-M) is now recorded with its
real SHA-256 (`31e35c80…7e5b`), pinned Hub commit and source URL, taken from the Hub API by the
*Fetch Model Metadata* workflow. Its two verification flags remain `false` until the owner has read
the licence and sets them; the adapter refuses to run until then. The 2-reference latent-blend
workflow is still the untested baseline: IP-Adapter/ControlNet conditioning is not implemented,
no GPU validation has occurred and no model comparison has been run.

## Recording the licence review
Setting `weights_licence_verified` and `ai_illustration_use_permitted` to true also requires
`licence_reviewed_by` (a named person, not a bot) and `licence_reviewed_on` (ISO date); the manifest check
refuses the model otherwise. Confirm the downloaded file's SHA-256 matches the manifest first. The
flags are currently false.
