"""Historical art-reference library with a per-image rights record.

Historical references teach presentation only (palette, line, paper, composition, plate
layout). They are never evidence of a plant's anatomy: an anatomy reference is a
photograph or specimen recorded in the plant's evidence dossier, not an entry here.
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from gardening.illustrations.publication_gate import sha256_file

PURPOSES = (
    "historical-style",
    "composition",
    "colour",
    "paper-printing",
    "engraving-technique",
    "plate-typography",
)
MANIFEST = "plant_illustrations/manifests/historical_reference_library.json"
DIRECTORY = "plant_illustrations/historical_style_references"
REQUIRED = (
    "id",
    "file",
    "source_url",
    "creator",
    "publication",
    "approximate_date",
    "copyright_status",
    "licence",
    "downloaded_at",
    "sha256",
    "intended_purpose",
    "rights_verified_by",
)
PERMISSIVE = ("public domain", "cc0", "pdm")


def validate_library(repo: Path) -> list[str]:
    path = repo / MANIFEST
    if not path.is_file():
        return [f"{MANIFEST} missing"]
    try:
        manifest = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [f"manifest unreadable: {error}"]
    if (
        not isinstance(manifest, dict)
        or manifest.get("schema_version") != 1
        or not isinstance(manifest.get("records"), list)
    ):
        return ["manifest must have schema_version 1 and a records list"]
    problems: list[str] = []
    seen_ids: set[str] = set()
    seen_hashes: set[str] = set()
    root = (repo / DIRECTORY).resolve()
    for record in manifest["records"]:
        ident = record.get("id", "?") if isinstance(record, dict) else "?"
        if not isinstance(record, dict):
            problems.append("a record is not an object")
            continue
        problems += [
            f"{ident}: {f} missing"
            for f in REQUIRED
            if not isinstance(record.get(f), str) or not record[f].strip()
        ]
        if record.get("purpose") not in PURPOSES:
            problems.append(
                f"{ident}: purpose must be one of {PURPOSES}; historical references are never anatomy evidence"
            )
        if record.get("ai_input_permitted") is not True:
            problems.append(f"{ident}: AI-input permission not recorded as true")
        elif not str(record.get("licence", "")).lower().startswith(PERMISSIVE) and not record.get(
            "permission_basis"
        ):
            problems.append(
                f"{ident}: non-public-domain licence needs an explicit permission_basis"
            )
        try:
            date.fromisoformat(str(record.get("downloaded_at", ""))[:10])
        except ValueError:
            problems.append(f"{ident}: downloaded_at must be an ISO date")
        if ident in seen_ids:
            problems.append(f"{ident}: duplicate id")
        seen_ids.add(ident)
        file = (repo / DIRECTORY / str(record.get("file", ""))).resolve()
        if root not in file.parents or not file.is_file():
            problems.append(f"{ident}: file not found inside {DIRECTORY}")
            continue
        digest = sha256_file(file)
        if digest != record.get("sha256"):
            problems.append(f"{ident}: sha256 differs from the file")
        if digest in seen_hashes:
            problems.append(f"{ident}: duplicate image bytes")
        seen_hashes.add(digest)
    return problems
