"""GPU-session runner for illustration jobs; the same code runs on Kaggle, Colab or a local GPU.

Run ``python -m gardening.illustrations.gpu_runner --request REQUEST --out OUT``. The runner never
approves anything: it verifies the checkpoint hash, generates the requested images, and writes
``result.json`` plus a log. It stops cleanly (exit 3) when no GPU is available and exits 4 when the
time budget is used up; rerunning the same command resumes from finished images.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from gardening.illustrations.gpu_jobs import ENGINE, JobError, load_request, request_sha256
from gardening.illustrations.publication_gate import sha256_file

EXIT_OK, EXIT_FAILED, EXIT_NO_GPU, EXIT_BUDGET, EXIT_REFUSED = 0, 1, 3, 4, 5
MIN_VRAM_MB = 14000


class GpuUnavailable(RuntimeError):
    pass


def detect_backend(env: dict[str, str] | None = None, modules: dict | None = None) -> str:
    env = os.environ if env is None else env
    modules = sys.modules if modules is None else modules
    if "KAGGLE_KERNEL_RUN_TYPE" in env or "KAGGLE_URL_BASE" in env:
        return "kaggle"
    if "google.colab" in modules or "COLAB_GPU" in env or "COLAB_RELEASE_TAG" in env:
        return "colab"
    return "local"


def detect_gpu(run: Callable[..., subprocess.CompletedProcess] = subprocess.run) -> dict:
    """Read the GPU from ``nvidia-smi``; raise ``GpuUnavailable`` rather than falling back to CPU."""
    try:
        out = run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=30,
        )
    except (OSError, subprocess.SubprocessError) as error:
        raise GpuUnavailable(f"nvidia-smi unavailable ({error})") from error
    line = out.stdout.strip().splitlines()[0] if out.returncode == 0 and out.stdout.strip() else ""
    if not line:
        raise GpuUnavailable("no NVIDIA GPU is attached to this session")
    name, _, memory = line.rpartition(",")
    try:
        return {"name": name.strip(), "vram_mb": int(memory.strip())}
    except ValueError as error:
        raise GpuUnavailable(f"unreadable nvidia-smi output: {line!r}") from error


def hint(backend: str) -> str:
    if backend == "colab":
        return "Colab: Runtime > Change runtime type > T4 GPU (free tier only; do not buy compute units)."
    if backend == "kaggle":
        return "Kaggle: Settings > Accelerator > GPU T4/P100 (check the weekly quota shown on your profile)."
    return "Attach an NVIDIA GPU."


def sha256_streaming(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 22), b""):
            digest.update(block)
    return digest.hexdigest()


def default_pipeline_factory(checkpoint: Path):  # pragma: no cover - needs a GPU
    import torch
    from diffusers import StableDiffusionXLImg2ImgPipeline

    pipe = StableDiffusionXLImg2ImgPipeline.from_single_file(
        str(checkpoint), torch_dtype=torch.float16, use_safetensors=True
    )
    pipe.enable_model_cpu_offload()
    pipe.enable_vae_tiling()

    def generate(prompt, negative, init, strength, steps, guidance, seed, width, height):
        generator = torch.Generator(device="cuda").manual_seed(seed)
        return pipe(
            prompt=prompt,
            negative_prompt=negative,
            image=init.resize((width, height)),
            strength=strength,
            num_inference_steps=steps,
            guidance_scale=guidance,
            generator=generator,
        ).images[0]

    libraries = {"torch": torch.__version__, "diffusers": __import__("diffusers").__version__}
    return generate, libraries


def _write(path: Path, data: dict) -> None:
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    temp.replace(path)


def run(
    request_path: Path,
    out_dir: Path,
    repo: Path,
    checkpoint: Path,
    *,
    max_minutes: float = 150,
    backend: str | None = None,
    gpu_probe: Callable[[], dict] = detect_gpu,
    pipeline_factory: Callable = default_pipeline_factory,
    clock: Callable[[], float] = time.monotonic,
    log: Callable[[str], None] = print,
) -> int:
    from PIL import Image

    backend = backend or detect_backend()
    try:
        request = load_request(request_path)
    except JobError as error:
        log(f"REFUSED: {error}")
        return EXIT_REFUSED
    try:
        gpu = gpu_probe()
    except GpuUnavailable as error:
        log(f"STOPPED: {error}. {hint(backend)} Nothing was generated and nothing was billed.")
        return EXIT_NO_GPU
    if gpu["vram_mb"] < MIN_VRAM_MB:
        log(
            f"STOPPED: {gpu['name']} has {gpu['vram_mb']} MB VRAM; SDXL here needs about {MIN_VRAM_MB} MB. {hint(backend)}"
        )
        return EXIT_NO_GPU
    bad = [
        r["path"]
        for r in request["references"]
        if not (repo / r["path"]).is_file() or sha256_file(repo / r["path"]) != r["sha256"]
    ]
    if bad:
        log(f"REFUSED: reference photographs missing or changed: {bad}")
        return EXIT_REFUSED
    if not checkpoint.is_file():
        log(
            f"REFUSED: checkpoint {checkpoint} not found (download the exact file named in the request)."
        )
        return EXIT_REFUSED
    actual = sha256_streaming(checkpoint)
    if actual != request["model"]["sha256"]:
        log("REFUSED: checkpoint sha256 differs from the manifest; it will not be loaded.")
        return EXIT_REFUSED

    out_dir.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(request_path, out_dir / "request.json")
    result_path = out_dir / "result.json"
    prior = json.loads(result_path.read_text(encoding="utf-8")) if result_path.is_file() else {}
    if prior.get("request_sha256") != request_sha256(request):
        prior = {}
    done = {
        i["index"]: i
        for i in prior.get("images", [])
        if (out_dir / i["file"]).is_file() and sha256_file(out_dir / i["file"]) == i["sha256"]
    }
    generate, libraries = pipeline_factory(checkpoint)
    primary = next((r for r in request["references"]), None)
    init = Image.open(repo / primary["path"]).convert("RGB")
    width, height = map(int, request["size"].split("x"))
    started = clock()
    result = {
        "schema_version": 1,
        "job_id": request["job_id"],
        "request_sha256": request_sha256(request),
        "backend": backend,
        "engine": ENGINE,
        "status": "partial",
        "gpu": gpu,
        "libraries": libraries,
        "checkpoint_sha256": actual,
        "started_utc": prior.get("started_utc")
        or datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "images": list(done.values()),
    }
    _write(result_path, result)
    code = EXIT_OK
    for item in request["images"]:
        if item["index"] in done:
            log(f"SKIP image {item['index']}: already generated")
            continue
        if (clock() - started) / 60 >= max_minutes:
            log("STOPPED: time budget used up; rerun the same command to resume.")
            code = EXIT_BUDGET
            break
        begin = clock()
        try:
            image = generate(
                request["prompt"],
                request["negative_prompt"],
                init,
                request["img2img_strength"],
                request["steps"],
                request["guidance_scale"],
                item["seed"],
                width,
                height,
            )
        except Exception as error:  # a GPU or memory failure must be recorded, not hidden
            log(f"FAILED image {item['index']}: {type(error).__name__}: {error}")
            result["status"] = "failed"
            result["error"] = f"{type(error).__name__}: {error}"[:500]
            _write(result_path, result)
            return EXIT_FAILED
        file = f"{request['job_id']}-{item['index']:02d}.png"
        image.convert("RGB").save(out_dir / file, "PNG")
        result["images"].append(
            {
                "index": item["index"],
                "file": file,
                "seed": item["seed"],
                "sha256": sha256_file(out_dir / file),
                "elapsed_seconds": round(clock() - begin, 1),
            }
        )
        _write(result_path, result)
        log(f"GENERATED image {item['index']} ({file})")
    if code == EXIT_OK:
        result["status"] = "completed"
        result["finished_utc"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    _write(result_path, result)
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--request", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    parser.add_argument("--checkpoint", type=Path, required=True)
    parser.add_argument("--max-minutes", type=float, default=150)
    parser.add_argument("--backend", choices=("kaggle", "colab", "local"))
    args = parser.parse_args(argv)
    return run(
        args.request,
        args.out,
        args.repo,
        args.checkpoint,
        max_minutes=args.max_minutes,
        backend=args.backend,
    )


if __name__ == "__main__":
    raise SystemExit(main())
