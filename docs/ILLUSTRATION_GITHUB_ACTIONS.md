# Illustration GitHub Actions

## Hosted candidate workflow

`.github/workflows/generate-gemini-illustrations.yml` is manually dispatched. Its default
is a dry run; set `dry_run` to `false` to request candidates. It supports the registered
Gemini and OpenAI providers, commits only pending/exploratory candidates and reports, and
does not approve or publish images. Configure provider keys as GitHub environment secrets
(`GEMINI_API_KEY`, `OPENAI_API_KEY`) in the `copilot` environment. Do not add credentials
to workflow files, variables or the repository.

## Self-hosted ComfyUI

`.github/workflows/generate-comfyui-illustrations.yml` targets a self-hosted Linux runner
in the `illustration-gpu-trusted` runner group and labelled `illustration-gpu`. The
repository/organization administrator must restrict this runner group to the exact
workflow path on the protected `main` ref; do not grant the group to arbitrary repository
workflows. Configure the `illustration-gpu` environment with `main` as its only allowed
deployment branch and required human approval before enabling the workflow. The in-file
branch condition is additional protection, not a substitute for these server-side
controls. If the group or environment is not configured, generation should remain
unavailable rather than falling back to an unrestricted runner.

The GPU job has `contents: read` only and does not persist checkout credentials. It uploads
candidate files as a short-lived artifact. A separate GitHub-hosted job, conditioned on
the protected `main` ref, receives `contents: write` solely to commit pending candidates.
GitHub's contents permission is repository-wide rather than path-scoped; the publish job
only stages the pending-candidate and reports directories, and must remain restricted to
the trusted `main` workflow. The machine administrator must install Python dependencies,
ComfyUI, the selected model and the model-specific workflow, then keep the ComfyUI server
available to the job (default loopback URL or `COMFYUI_SERVER` repository variable).
The workflow path must be a repository-relative file present in the checked-out `main`
branch. This is a manually dispatched candidate-generation workflow; it does not approve
or publish its output.

Before enabling it, protect the runner and environment: do not run untrusted pull-request
code on a machine that has model credentials or sensitive files and constrain repository
access. The checked-in Actions are pinned to immutable commit SHAs; review and update those
pins through normal dependency maintenance.

The ComfyUI job has not been demonstrated on GPU hardware in this environment. A
successful YAML parse is not a live workflow, generation or model-quality result.

## Workflow inventory

| Workflow | Runner | Secrets | Writes |
|---|---|---|---|
| validate-botanical-evidence | hosted | none | no |
| generate-botanical-illustrations (dry-run default) | hosted | none | no |
| generate-comfyui-illustrations | protected self-hosted GPU, `illustration-gpu` environment, main + dispatch only | none | generate job read-only; separate publish job runs `verify-artifact` |
| generate-gemini-illustrations (optional, hosted, paid) | hosted | Gemini key in generate job only | separate publish job, no secrets |
| audit-illustration-candidates / audit-illustration-library | hosted | none | no; never approve |
| build-encyclopedia | hosted | none | runs evidence, reference and library gates |

All actions are pinned to commit SHAs. `workflow_file` inputs are restricted to
`comfyui/workflows/*.json`. Tests parse every workflow YAML (`tests/unit/test_illustration_optimization.py`).
Required repository setup not testable here: the `illustration-gpu` environment with reviewers,
the `illustration-gpu-trusted` runner group, and an https `COMFYUI_SERVER` variable.

## Added workflows (all run successfully once on `main`)
* `acquire-historical-references.yml` – BL engravings to unverified candidates (commits via `verify-historical` guard).
* `historical-reference-catalogue.yml` – read-only catalogue + ZIP artifact.
* `botanical-evidence-audit.yml` – manual + weekly evidence/link audit, uploads reports.
* `fetch-model-metadata.yml` – read-only Hugging Face checkpoint metadata.

## Known `action_required` on Validate Botanical Evidence
Push-triggered runs of `validate-botanical-evidence.yml` finish `action_required` with zero jobs. This
is GitHub's run-approval gate (Settings → Actions → General → fork/approval policy), not a code
failure; it was not bypassed. A repository admin must approve the run or adjust the policy.
Workflow-dispatch runs of the other workflows are unaffected.

## Pilot workflows
* `pilot-evidence-draft.yml` – network, read-only: UNVERIFIED GBIF draft, Commons photographs queued for review, preflight summary; uploads an artifact, commits nothing.
* `pilot-generate-bleeding-heart.yml` – GPU runner: `pilot preflight` must pass before `pilot run`; candidates published through `verify-artifact` as pending review. Untested on GPU (no runner or licence flags yet).
