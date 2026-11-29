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
