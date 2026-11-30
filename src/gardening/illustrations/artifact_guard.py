"""Gate for candidate artifacts moving from the GPU job to the trusted publishing job.

The generating job executes model code, so its output is treated as untrusted: only regular
PNG/JSON/report files under ``pending_review`` and ``reports`` are accepted, every image needs
a sidecar whose hash matches and whose status is still pending review, and nothing may claim
approval.
"""

from __future__ import annotations

import json
from pathlib import Path

from gardening.illustrations.publication_gate import sha256_file

ALLOWED_ROOTS = ("pending_review", "exploratory", "reports", "pilot")
PILOT_SUFFIXES = {".json", ".md"}
ALLOWED_SUFFIXES = {".png", ".json", ".jsonl", ".csv", ".md"}
MAX_FILE_BYTES = 200 * 1024 * 1024
MAX_FILES = 5000


def verify_artifact(root: Path) -> list[str]:
    problems: list[str] = []
    if not root.is_dir():
        return [f"{root} is not a directory"]
    base = root.resolve()
    count = 0
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_symlink():
            problems.append(f"{rel}: symbolic links are not allowed")
            continue
        if path.is_dir():
            if len(rel.parts) == 1 and rel.parts[0] not in ALLOWED_ROOTS:
                problems.append(f"{rel}: top-level directory not allowed")
            continue
        count += 1
        if count > MAX_FILES:
            problems.append("too many files")
            break
        if base not in path.resolve().parents or rel.parts[0] not in ALLOWED_ROOTS:
            problems.append(f"{rel}: outside the allowed directories {ALLOWED_ROOTS}")
        elif path.suffix.lower() not in ALLOWED_SUFFIXES:
            problems.append(f"{rel}: file type not allowed")
        elif rel.parts[0] == "pilot" and path.suffix.lower() not in PILOT_SUFFIXES:
            problems.append(f"{rel}: pilot records may only be JSON or Markdown")
        elif path.stat().st_size > MAX_FILE_BYTES:
            problems.append(f"{rel}: file too large")
        elif rel.parts[0] == "pending_review" and path.suffix.lower() == ".png":
            problems.extend(_image_problems(path, rel))
        elif (
            rel.parts[0] == "pending_review"
            and path.suffix.lower() == ".json"
            and not path.with_suffix(".png").is_file()
        ):
            problems.append(f"{rel}: sidecar without an image")
    return problems


def _image_problems(path: Path, rel: Path) -> list[str]:
    try:
        meta = json.loads(path.with_suffix(".json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return [f"{rel}: missing or unreadable sidecar"]
    problems = []
    if not isinstance(meta, dict):
        return [f"{rel}: sidecar is not an object"]
    if meta.get("status") != "pending-human-review":
        problems.append(f"{rel}: sidecar status must be pending-human-review")
    if "review" in meta:
        problems.append(f"{rel}: sidecar must not carry a review/approval block")
    if meta.get("image_sha256") != sha256_file(path):
        problems.append(f"{rel}: image hash differs from sidecar")
    if len(rel.parts) != 3:
        problems.append(f"{rel}: expected pending_review/<PLANT_KEY>/<file>.png")
    return problems
