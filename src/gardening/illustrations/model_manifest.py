"""Reproducible ComfyUI model, workflow and node manifest.

A workflow may only run when every model it loads is listed with exact weights licence
evidence and a SHA-256, and every node class is on the allowlist. A code licence is not a
weights licence: ``weights_licence_verified`` must be set by a person who read the licence
that covers the exact checkpoint file. Placeholder entries never pass.
"""

from __future__ import annotations

import hashlib
import json
import re
from datetime import date
from pathlib import Path

MODEL_INPUTS = {
    "ckpt_name": "checkpoints",
    "lora_name": "loras",
    "vae_name": "vae",
    "control_net_name": "controlnet",
    "unet_name": "unet",
    "clip_name": "clip",
    "ipadapter_file": "ipadapter",
}
SHA256_LENGTH = 64
REQUIRED_MODEL_FIELDS = (
    "kind",
    "version",
    "sha256",
    "weights_licence",
    "weights_licence_url",
    "source_url",
)


def load_manifest(path: Path) -> dict:
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"model manifest unreadable: {error}") from error
    if not isinstance(manifest, dict) or manifest.get("schema_version") != 1:
        raise ValueError("model manifest must be an object with schema_version 1")
    for section in ("models", "workflows", "allowed_node_classes"):
        if section not in manifest:
            raise ValueError(f"model manifest lacks {section}")
    return manifest


def _is_sha(value: object) -> bool:
    return (
        isinstance(value, str)
        and len(value) == SHA256_LENGTH
        and all(c in "0123456789abcdef" for c in value)
    )


def model_problems(name: str, entry: object) -> list[str]:
    if not isinstance(entry, dict):
        return [f"model {name}: entry is not an object"]
    problems = [
        f"model {name}: {f} missing"
        for f in REQUIRED_MODEL_FIELDS
        if not isinstance(entry.get(f), str) or not entry[f].strip()
    ]
    if not _is_sha(entry.get("sha256")):
        problems.append(f"model {name}: sha256 is not a recorded 64-hex digest")
    if entry.get("weights_licence_verified") is not True:
        problems.append(f"model {name}: weights licence not verified by a person")
    if entry.get("ai_illustration_use_permitted") is not True:
        problems.append(f"model {name}: licence does not record permission for this use")
    if (
        entry.get("weights_licence_verified") is True
        or entry.get("ai_illustration_use_permitted") is True
    ):
        reviewer = str(entry.get("licence_reviewed_by", "")).strip()
        if not reviewer or re.search(
            r"bot\b|\[bot\]|copilot|github-actions|automat|\bai\b", reviewer, re.IGNORECASE
        ):
            problems.append(
                f"model {name}: licence_reviewed_by must name the person who read the licence"
            )
        try:
            date.fromisoformat(str(entry.get("licence_reviewed_on", "")).strip())
        except ValueError:
            problems.append(f"model {name}: licence_reviewed_on must be an ISO date")
    return problems


def workflow_models(workflow: dict) -> dict[str, str]:
    """Map referenced model filename -> input kind across all nodes."""
    found: dict[str, str] = {}
    for node in workflow.values():
        inputs = node.get("inputs", {}) if isinstance(node, dict) else {}
        for field in MODEL_INPUTS:
            if isinstance(inputs.get(field), str):
                found[inputs[field]] = field
    return found


def check_workflow(workflow: dict, workflow_path: Path, manifest: dict) -> list[str]:
    problems: list[str] = []
    allowed = set(manifest["allowed_node_classes"])
    for node_id, node in workflow.items():
        if not isinstance(node, dict) or "class_type" not in node:
            problems.append(f"node {node_id} is not a ComfyUI API node")
        elif node["class_type"] not in allowed:
            problems.append(
                f"node {node_id}: class {node['class_type']!r} is not on the node allowlist"
            )
    registered = manifest["workflows"].get(workflow_path.name)
    digest = hashlib.sha256(workflow_path.read_bytes()).hexdigest()
    if not isinstance(registered, dict):
        problems.append(f"workflow {workflow_path.name} is not registered in the manifest")
    else:
        if registered.get("sha256") != digest:
            problems.append(f"workflow {workflow_path.name} checksum differs from the manifest")
        if not registered.get("version"):
            problems.append(f"workflow {workflow_path.name} has no version")
    for name in workflow_models(workflow):
        problems.extend(
            model_problems(name, manifest["models"].get(name))
            if name in manifest["models"]
            else [f"model {name} is not in the manifest"]
        )
    return problems


def provenance(workflow: dict, workflow_path: Path, manifest: dict) -> dict:
    return {
        "workflow_version": manifest["workflows"].get(workflow_path.name, {}).get("version"),
        "models": {
            name: {
                k: manifest["models"][name].get(k)
                for k in ("kind", "version", "sha256", "weights_licence", "weights_licence_url")
            }
            for name in workflow_models(workflow)
            if name in manifest["models"]
        },
    }


def verify_model_files(workflow: dict, manifest: dict, models_dir: Path) -> list[str]:
    """Hash the model files on disk and compare with the manifest (slow; runs on the GPU host)."""
    problems = []
    for name, field in workflow_models(workflow).items():
        path = models_dir / MODEL_INPUTS[field] / name
        if not path.is_file():
            problems.append(f"model file {path} not found")
            continue
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1 << 20), b""):
                digest.update(chunk)
        if digest.hexdigest() != manifest["models"].get(name, {}).get("sha256"):
            problems.append(f"model file {name} checksum differs from the manifest")
    return problems
