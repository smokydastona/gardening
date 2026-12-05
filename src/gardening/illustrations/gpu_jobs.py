"""CPU-side contract for free-GPU illustration jobs (Kaggle, Colab or a local GPU).

``prepare`` turns an evidence-eligible plant into a self-contained, hashed request. A GPU
session runs it with ``gpu_runner`` and returns images plus ``result.json``. ``validate_result``
and ``ingest`` (CPU only) re-check the evidence, model clearance, hashes and image files and
only then store the images as *pending human review* candidates. Nothing is ever approved here,
and historical assets are never touched.
"""

from __future__ import annotations

import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

from gardening.illustrations import manager, model_manifest
from gardening.illustrations.evidence import evidence_snapshot, load_evidence, read_registry
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.providers import GenerationResult
from gardening.illustrations.publication_gate import keyify, sha256_file, sha256_json

SCHEMA_VERSION = 1
JOBS_DIR = "plant_illustrations/gpu_jobs"
RESULTS_DIR = "plant_illustrations/gpu_results"
DEFAULT_MODEL = "sd_xl_base_1.0.safetensors"
DEFAULT_MANIFEST = "comfyui/model_manifest.json"
BACKENDS = ("kaggle", "colab", "local")
ENGINE = "diffusers-sdxl-img2img"
ENGINE_NOTE = (
    "UNTESTED: SDXL img2img from the primary whole-plant reference photograph. Not IP-Adapter and not "
    "ControlNet; no live generation has been verified."
)
JOB_ID = re.compile(r"^JOB-[a-z0-9-]+-[a-z0-9-]+-[0-9a-f]{8}$")
RESULT_SUFFIXES = {".png", ".json", ".log", ".txt"}
MAX_IMAGES = 8


class JobError(ValueError):
    """The request or result is not acceptable."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _git_head(repo: Path) -> str:
    try:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], cwd=repo, capture_output=True, text=True, check=True
        ).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return ""


def request_sha256(request: dict) -> str:
    return sha256_json(request)


def model_clearance(repo: Path, manifest_path: Path, model: str) -> tuple[dict, list[str]]:
    manifest = model_manifest.load_manifest(manifest_path)
    entry = manifest["models"].get(model)
    if entry is None:
        return {}, [f"model {model} is not in the manifest"]
    return entry, model_manifest.model_problems(model, entry)


def prepare(
    repo: Path,
    plant_id: str,
    *,
    style_id: str = "edwardian-watercolour",
    count: int = 1,
    size: str = "832x1216",
    steps: int = 40,
    guidance: float = 6.5,
    strength: float = 0.6,
    model: str = DEFAULT_MODEL,
    manifest: Path | None = None,
    write: bool = True,
) -> dict:
    """Build a job request, or raise ``JobError`` naming every reason nothing can be generated."""
    if isinstance(count, bool) or not 1 <= count <= MAX_IMAGES:
        raise JobError(f"count must be 1-{MAX_IMAGES}")
    if not re.fullmatch(r"\d{3,4}x\d{3,4}", size) or any(int(v) % 8 for v in size.split("x")):
        raise JobError("size must be WxH with both sides divisible by 8")
    if not 0.2 <= strength <= 0.9:
        raise JobError("strength must be between 0.2 and 0.9")
    row = next((r for r in read_registry(repo) if r["plant_id"] == plant_id), None)
    if row is None:
        raise JobError(f"unknown plant_id {plant_id}")
    check = load_evidence(repo, row)
    entry, model_issues = model_clearance(repo, manifest or repo / DEFAULT_MANIFEST, model)
    reasons = list(check.problems) + model_issues
    if reasons:
        raise JobError("; ".join(reasons[:8]))
    spec = build_prompt(
        check.prompt_evidence,
        row["category"],
        row.get("subcategory", ""),
        has_style_reference=False,
        style_id=style_id,
    )
    key = keyify(row["display_name"])
    fingerprint = manager.input_fingerprint(spec, check, list(check.reference_paths))
    references = [
        {"path": p.relative_to(repo).as_posix(), "sha256": sha256_file(p)}
        for p in check.reference_paths
    ]
    job_id = f"JOB-{key.lower().replace('_', '-')}-{style_id}-{fingerprint[:8]}"
    request = {
        "schema_version": SCHEMA_VERSION,
        "job_id": job_id,
        "plant_id": plant_id,
        "plant_key": key,
        "created_utc": _now(),
        "source_commit": _git_head(repo),
        "engine": ENGINE,
        "engine_note": ENGINE_NOTE,
        "style_id": style_id,
        "prompt": spec["prompt"],
        "prompt_sha256": spec["prompt_sha256"],
        "prompt_version": spec["prompt_version"],
        "art_direction": spec["art_direction"],
        "negative_prompt": "text, letters, labels, watermark, signature, photograph, 3d render, cartoon",
        "size": size,
        "steps": steps,
        "guidance_scale": guidance,
        "img2img_strength": strength,
        "images": [
            {"index": i, "seed": manager.derive_seed(key, fingerprint, i)}
            for i in range(1, count + 1)
        ],
        "references": references,
        "input_fingerprint_sha256": fingerprint,
        **evidence_snapshot(check),
        "model": {
            "name": model,
            "sha256": entry["sha256"],
            "size_bytes": entry.get("size_bytes"),
            "source_url": entry["source_url"],
            "weights_licence": entry["weights_licence"],
            "licence_reviewed_by": entry["licence_reviewed_by"],
            "licence_reviewed_on": entry["licence_reviewed_on"],
        },
    }
    if write:
        target = repo / JOBS_DIR / job_id
        target.mkdir(parents=True, exist_ok=True)
        (target / "request.json").write_text(
            json.dumps(request, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
    return request


def load_request(path: Path) -> dict:
    try:
        request = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise JobError(f"request unreadable: {error}") from error
    problems = request_problems(request)
    if problems:
        raise JobError("; ".join(problems))
    return request


def request_problems(request: object) -> list[str]:
    if not isinstance(request, dict):
        return ["request is not an object"]
    required = (
        "schema_version",
        "job_id",
        "plant_id",
        "plant_key",
        "prompt",
        "size",
        "steps",
        "guidance_scale",
        "img2img_strength",
        "images",
        "references",
        "model",
        "input_fingerprint_sha256",
        "evidence_sha256",
    )
    problems = [f"request lacks {f}" for f in required if f not in request]
    if problems:
        return problems
    if request["schema_version"] != SCHEMA_VERSION:
        problems.append("unsupported schema_version")
    if not JOB_ID.match(str(request["job_id"])):
        problems.append("invalid job_id")
    if not request["references"]:
        problems.append("a request needs at least one reference photograph")
    if not isinstance(request["images"], list) or not 1 <= len(request["images"]) <= MAX_IMAGES:
        problems.append("images must list 1-8 entries")
    return problems


def validate_result(
    repo: Path, results: Path, *, manifest: Path | None = None
) -> tuple[dict, dict, list[str]]:
    """Return (request, result, problems). Any problem means the result must not be ingested."""
    problems: list[str] = []
    request_file = results / "request.json"
    result_file = results / "result.json"
    if not request_file.is_file() or not result_file.is_file():
        return {}, {}, ["results need request.json and result.json"]
    request = load_request(request_file)
    result = json.loads(result_file.read_text(encoding="utf-8"))
    if result.get("job_id") != request["job_id"] or results.name != request["job_id"]:
        problems.append("job_id mismatch between folder, request and result")
    if result.get("request_sha256") != request_sha256(request):
        problems.append("result was produced from a different request")
    if result.get("backend") not in BACKENDS:
        problems.append(f"backend must be one of {BACKENDS}")
    if result.get("status") not in ("completed", "partial", "failed"):
        problems.append("invalid status")
    if result.get("checkpoint_sha256") != request["model"]["sha256"]:
        problems.append("checkpoint actually loaded does not match the manifest hash")
    if not isinstance(result.get("gpu"), dict) or not result["gpu"].get("name"):
        problems.append("result does not record the GPU used")
    for path in results.iterdir():
        if path.is_symlink() or path.suffix.lower() not in RESULT_SUFFIXES or not path.is_file():
            problems.append(f"{path.name}: not an allowed result file")
    seeds = {i["index"]: i["seed"] for i in request["images"]}
    for item in result.get("images", []):
        file = results / str(item.get("file", ""))
        if item.get("index") not in seeds or item.get("seed") != seeds[item.get("index")]:
            problems.append(f"{item.get('file')}: index or seed differs from the request")
            continue
        if not file.is_file() or sha256_file(file) != item.get("sha256"):
            problems.append(f"{item.get('file')}: missing or hash mismatch")
            continue
        try:
            with Image.open(file) as image:
                image.verify()
            with Image.open(file) as image:
                if f"{image.width}x{image.height}" != request["size"]:
                    problems.append(
                        f"{file.name}: size {image.width}x{image.height} differs from {request['size']}"
                    )
        except OSError:
            problems.append(f"{file.name}: not a valid image")
    row = next((r for r in read_registry(repo) if r["plant_id"] == request["plant_id"]), None)
    if row is None:
        problems.append("plant no longer in the registry")
        return request, result, problems
    check = load_evidence(repo, row)
    if not check.eligible:
        problems.append("evidence gate no longer passes: " + "; ".join(check.problems[:3]))
    elif (
        evidence_snapshot(check)["evidence_sha256"] != request["evidence_sha256"]
        or [sha256_file(p) for p in check.reference_paths] != request["reference_sha256"]
    ):
        problems.append("evidence or reference photographs changed since the request was prepared")
    _, model_issues = model_clearance(
        repo, manifest or repo / DEFAULT_MANIFEST, request["model"]["name"]
    )
    problems += model_issues
    return request, result, problems


def ingest(repo: Path, results: Path, *, manifest: Path | None = None) -> list[Path]:
    """Store validated images as pending-review candidates; raises ``JobError`` on any problem."""
    request, result, problems = validate_result(repo, results, manifest=manifest)
    if problems:
        raise JobError("; ".join(problems[:8]))
    row = next(r for r in read_registry(repo) if r["plant_id"] == request["plant_id"])
    check = load_evidence(repo, row)
    spec = build_prompt(
        check.prompt_evidence,
        row["category"],
        row.get("subcategory", ""),
        has_style_reference=False,
        style_id=request["style_id"],
    )
    if spec["prompt_sha256"] != request["prompt_sha256"]:
        raise JobError(
            "the prompt template changed since the request was prepared; prepare a new job"
        )
    stored: list[Path] = []
    for item in result["images"]:
        name = f"{result['backend']}-sdxl-base-p{request['prompt_version']}-{request['style_id']}-i{request['input_fingerprint_sha256'][:8]}-{request['size']}-{item['index']:02d}"
        target = repo / manager.PENDING / request["plant_key"] / f"{name}.png"
        if target.exists():
            continue
        generation = GenerationResult(
            image=(results / item["file"]).read_bytes(),
            provider=f"gpu-{result['backend']}",
            model=request["model"]["name"],
            parameters={
                "engine": request["engine"],
                "engine_note": request["engine_note"],
                "job_id": request["job_id"],
                "steps": request["steps"],
                "guidance_scale": request["guidance_scale"],
                "img2img_strength": request["img2img_strength"],
                "negative_prompt": request["negative_prompt"],
                "checkpoint_sha256": result["checkpoint_sha256"],
                "gpu": result["gpu"],
                "libraries": result.get("libraries", {}),
                "request_sha256": result["request_sha256"],
            },
            elapsed_seconds=float(item.get("elapsed_seconds", 0.0)),
        )
        manager._store_candidate(
            repo,
            row,
            check,
            spec,
            generation,
            target,
            name,
            None,
            None,
            request["size"],
            "standard",
            request["input_fingerprint_sha256"],
            item["seed"],
        )
        manager.journal(
            repo,
            {
                "plant_id": request["plant_id"],
                "candidate": name,
                "event": "ingested",
                "job_id": request["job_id"],
            },
        )
        stored.append(target)
    return stored


def status(repo: Path) -> list[dict]:
    rows = []
    for request in sorted((repo / JOBS_DIR).glob("JOB-*/request.json")):
        job = request.parent.name
        result = repo / RESULTS_DIR / job / "result.json"
        rows.append(
            {"job_id": job, "result": "returned" if result.is_file() else "awaiting GPU run"}
        )
    return rows
