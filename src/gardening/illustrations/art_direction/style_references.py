from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image

from gardening.illustrations.publication_gate import sha256_file


def load_style_reference(path: Path) -> dict[str, str | bool]:
    """Validate rights metadata for an image used only as visual-style conditioning."""
    manifest_path = path.with_suffix(path.suffix + ".style.json")
    try:
        manifest_bytes = manifest_path.read_bytes()
        manifest = json.loads(manifest_bytes)
    except (OSError, json.JSONDecodeError) as error:
        raise ValueError(
            f"style reference needs a readable rights manifest: {manifest_path}"
        ) from error
    if (
        not isinstance(manifest, dict)
        or isinstance(manifest.get("schema_version"), bool)
        or manifest.get("schema_version") != 1
    ):
        raise ValueError("style reference rights manifest schema_version must be 1")
    if manifest.get("file") != path.name:
        raise ValueError("style reference rights manifest file does not match the image")
    try:
        with Image.open(path) as image:
            image.verify()
    except OSError as error:
        raise ValueError(f"style reference is not a valid image: {path}") from error
    actual_digest = sha256_file(path)
    if manifest.get("image_sha256") != actual_digest:
        raise ValueError("style reference image hash does not match its rights manifest")
    if manifest.get("visual_scope") != "style-only":
        raise ValueError("style reference visual_scope must be style-only")
    if manifest.get("ai_input_permitted") is not True:
        raise ValueError("style reference must explicitly permit AI input")
    required = (
        "creator",
        "license",
        "permission_basis",
        "rights_verified_by",
        "rights_verified_at",
    )
    details = {}
    for field in required:
        value = manifest.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"style reference rights manifest requires {field}")
        details[field] = value.strip()
    try:
        date.fromisoformat(details["rights_verified_at"])
    except ValueError as error:
        raise ValueError("style reference rights_verified_at must be YYYY-MM-DD") from error
    source_url = manifest.get("source_url", "")
    if not isinstance(source_url, str):
        raise ValueError("style reference source_url must be a string")
    if source_url:
        parsed = urlparse(source_url)
        if parsed.scheme not in ("https", "http") or not parsed.netloc:
            raise ValueError("style reference source_url must be an HTTP(S) URL")
    return {
        "file": path.name,
        "image_sha256": actual_digest,
        "rights_manifest_sha256": hashlib.sha256(manifest_bytes).hexdigest(),
        "source_url": source_url,
        **details,
        "visual_scope": "style-only",
        "ai_input_permitted": True,
    }
