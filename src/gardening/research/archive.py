"""Versioned, offline source archive with explicit redistribution provenance."""

from __future__ import annotations

import hashlib
import json
import re
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

from gardening.research.assessment import AUTHORITY_HOSTS, SEARCH_PATH

INDEX = Path("research/archive/index.json")
OBJECTS = Path("research/archive/objects")
SOURCE_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}\Z")
DIGEST = re.compile(r"[0-9a-f]{64}\Z")
MAX_BYTES = 10_000_000


def _read_index(repo: Path) -> dict:
    path = repo / INDEX
    if path.is_symlink() or repo.resolve() not in path.resolve().parents:
        raise ValueError("Research archive index must be inside the repository")
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Cannot read research archive index: {error}") from error
    if not isinstance(value, dict) or type(value.get("schema_version")) is not int \
            or value["schema_version"] != 1 or not isinstance(value.get("records"), list):
        raise ValueError("Invalid research archive index schema")
    return value


def _required_text(data: dict, key: str) -> str:
    value = data.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Research archive missing {key}")
    return value


def _check_record(repo: Path, entry: object) -> tuple[str, str, Path]:
    if not isinstance(entry, dict) or not isinstance(entry.get("source"), dict) \
            or not isinstance(entry.get("redistribution"), dict):
        raise ValueError("Invalid research archive record")
    source, rights = entry["source"], entry["redistribution"]
    source_id = _required_text(source, "source_id")
    digest = _required_text(source, "sha256")
    if not SOURCE_ID.fullmatch(source_id) or not DIGEST.fullmatch(digest):
        raise ValueError("Invalid research archive source ID or digest")
    for key in ("title", "publisher", "url", "publication_id", "content_type",
                "record_locator", "retrieved_at_utc", "accessed_at", "capture_method"):
        _required_text(source, key)
    for key in ("license", "license_url", "attribution", "basis"):
        _required_text(rights, key)
    if rights.get("redistribution_permitted") is not True:
        raise ValueError("Research archive redistribution permission is not established")
    parsed_rights = urlsplit(rights["license_url"])
    if parsed_rights.scheme != "https" or not parsed_rights.hostname \
            or parsed_rights.username or parsed_rights.password:
        raise ValueError("Research archive licence URL must be an absolute HTTPS URL")
    url = source["url"]
    parsed = urlsplit(url)
    authority = AUTHORITY_HOSTS.get((parsed.hostname or "").lower())
    if (parsed.scheme != "https" or parsed.username or parsed.password or not authority
            or authority[1] in {"gbif", "itis"} or SEARCH_PATH.search(parsed.path)
            or any(key.casefold() in {"q", "query", "search", "name", "srchkey"}
                   for key, _ in parse_qsl(parsed.query))
            or authority[0] != source["publisher"] or source.get("final_url") != url
            or source.get("http_status") != 200
            or source.get("retrieval_method") != "official_institution_record"
            or source.get("adapter") != "quoted_evidence_v1"):
        raise ValueError("Research archive source provenance is incomplete or invalid")
    try:
        retrieved = datetime.fromisoformat(source["retrieved_at_utc"])
        if (retrieved.tzinfo is None or retrieved > datetime.now(timezone.utc)
                or retrieved.astimezone(timezone.utc).date().isoformat() != source["accessed_at"]):
            raise ValueError("invalid retrieval date")
    except ValueError as error:
        raise ValueError("Research archive retrieval timestamp is invalid") from error
    expected = OBJECTS / f"{digest}.txt"
    if source.get("snapshot_path") != expected.as_posix():
        raise ValueError("Research archive object path does not match its digest")
    path = repo / expected
    if path.is_symlink() or not path.is_file() or repo.resolve() not in path.resolve().parents:
        raise ValueError(f"Research archive object missing or outside repository: {expected}")
    body = path.read_bytes()
    if len(body) > MAX_BYTES or hashlib.sha256(body).hexdigest() != digest:
        raise ValueError(f"Research archive object hash or size mismatch: {expected}")
    if source.get("response_sha256") != digest:
        raise ValueError("Research archive response hash does not match object")
    if source["capture_method"] not in {"http", "browser_dom"}:
        raise ValueError("Research archive capture method is invalid")
    if source["capture_method"] == "browser_dom" and not source.get("browser_version"):
        raise ValueError("Research archive browser version is missing")
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError as error:
        raise ValueError("Research archive object is not UTF-8") from error
    if source["record_locator"] not in text:
        raise ValueError("Research archive locator is absent from object")
    return source_id, digest, path


def validate_archive(repo: Path) -> list[dict]:
    """Validate all indexed objects and reject duplicate versions and unindexed objects."""
    repo = Path(repo)
    records = _read_index(repo)["records"]
    seen: set[tuple[str, str]] = set()
    indexed: set[Path] = set()
    for entry in records:
        source_id, digest, path = _check_record(repo, entry)
        if (source_id, digest) in seen:
            raise ValueError(f"Duplicate research archive version: {source_id} {digest}")
        seen.add((source_id, digest))
        indexed.add(path)
    objects = repo / OBJECTS
    if objects.is_symlink():
        raise ValueError("Research archive objects directory is invalid")
    if objects.exists():
        if not objects.is_dir():
            raise ValueError("Research archive objects directory is invalid")
        for path in objects.iterdir():
            if path not in indexed:
                raise ValueError(f"Unindexed research archive object: {path.name}")
    return records


def _atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=path.parent, prefix=f".{path.name}.", delete=False) as out:
            temporary = Path(out.name)
            out.write(data)
        temporary.replace(path)
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)


def archive_source(repo: Path, source: dict, redistribution: dict) -> dict:
    """Promote a captured source only after explicit redistribution permission is recorded."""
    repo = Path(repo)
    lock = repo / "build" / "research" / "archive.lock"
    lock.parent.mkdir(parents=True, exist_ok=True)
    try:
        lock.mkdir()
    except FileExistsError as error:
        raise ValueError("Research archive promotion is locked; check for an active or interrupted writer") from error
    try:
        return _archive_source_locked(repo, source, redistribution)
    finally:
        lock.rmdir()


def _archive_source_locked(repo: Path, source: dict, redistribution: dict) -> dict:
    records = validate_archive(repo)
    if not isinstance(source, dict) or not isinstance(redistribution, dict):
        raise ValueError("Source and redistribution metadata must be objects")
    source_id = _required_text(source, "source_id")
    digest = _required_text(source, "sha256")
    if not SOURCE_ID.fullmatch(source_id) or not DIGEST.fullmatch(digest):
        raise ValueError("Invalid research archive source ID or digest")
    snapshot_value = _required_text(source, "snapshot_path")
    snapshot = (repo / snapshot_value).resolve()
    if repo.resolve() not in snapshot.parents or not snapshot.is_file():
        raise ValueError("Captured snapshot is missing or outside the repository")
    body = snapshot.read_bytes()
    if len(body) > MAX_BYTES or hashlib.sha256(body).hexdigest() != digest:
        raise ValueError("Captured snapshot hash or size mismatch")
    archived = dict(source)
    archived["snapshot_path"] = (OBJECTS / f"{digest}.txt").as_posix()
    entry = {"source": archived, "redistribution": dict(redistribution)}
    for existing in records:
        if existing["source"]["source_id"] == source_id and existing["source"]["sha256"] == digest:
            if existing != entry:
                raise ValueError("Archived version already exists with different metadata")
            return existing
    destination = repo / archived["snapshot_path"]
    already_present = destination.exists()
    if destination.is_symlink():
        raise ValueError("Research archive object must not be a symlink")
    if already_present:
        _check_record(repo, entry)
    else:
        _atomic_write(destination, body)
        try:
            _check_record(repo, entry)
        except (ValueError, OSError):
            destination.unlink(missing_ok=True)
            raise
    records.append(entry)
    records.sort(key=lambda item: (item["source"]["source_id"], item["source"]["sha256"]))
    data = json.dumps({"schema_version": 1, "records": records}, indent=2, ensure_ascii=False)
    try:
        _atomic_write(repo / INDEX, (data + "\n").encode("utf-8"))
    except OSError:
        if not already_present:
            destination.unlink(missing_ok=True)
        raise
    return entry
