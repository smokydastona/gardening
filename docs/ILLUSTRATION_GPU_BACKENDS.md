# Free-GPU illustration backends

GitHub Actions is the CPU control plane (no GPU, no credentials, no paid fallback). Image generation runs in a
manually started free Kaggle or Colab session, or on any local NVIDIA GPU, through one shared contract.

**Status:** implemented and tested with mocks only. No real generation has been run; the SDXL img2img engine
(`diffusers-sdxl-img2img`, primary whole-plant reference at `img2img_strength`) is untested and is not IP-Adapter
or ControlNet. Implementation, a successful GPU run and botanical acceptance are separate milestones.

## Flow

1. `GPU Job Check` workflow (or `gardening illustrations gpu prepare --plant ID --check`) runs the evidence gate
   and the model-licence clearance. It stops with every reason if either fails. A job needs a human-verified
   dossier, permitted reference photographs and an SDXL manifest entry whose flags were set by a named person.
2. Open `notebooks/kaggle_generate.ipynb` or `notebooks/colab_generate.ipynb` (rendered from one template by
   `gardening illustrations gpu notebooks`), choose a free GPU, set the plant, and run all cells. The notebook
   re-runs `prepare` on its checkout, downloads the exact checkpoint, and runs `gpu_runner`.
3. `gpu_runner` stops with exit 3 when no GPU (or under 14 GB VRAM) is present, 4 when the time budget ends
   (rerun the same command to resume finished images), 5 when anything fails verification (request, reference
   hashes, checkpoint sha256), and 1 on a generation failure. It records GPU, libraries, checkpoint hash, seeds and
   timings in `result.json`.
4. Commit the returned folder to `plant_illustrations/gpu_results/<job_id>/`, then run `GPU Result Ingest` (or
   `gardening illustrations gpu ingest`). It re-checks hashes, image files, that the evidence and references are
   unchanged, and the model clearance, then stores the images under `pending_review/` as pending human review.

## Rules

- Quotas cannot be read by code. Check the weekly GPU quota in the Kaggle or Colab interface; never buy compute
  units. The runner only refuses to start without a suitable GPU and never switches provider.
- Generated images enter `pending_review` only; they never overwrite historical assets or `approved/`, and the
  historical review package is independent of this pipeline.
- Requests are hashed; results must carry the same request hash, seeds and the manifest checkpoint hash.
