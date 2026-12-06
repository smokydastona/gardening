"""Audit duplicate payloads and duplicate documentation without deleting evidence."""

from __future__ import annotations

import csv
import hashlib
import json
import subprocess
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "reports" / "REDUNDANCY_AUDIT.json"


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    paths = [ROOT / path for path in git("ls-files", "-z").split("\0") if path]
    by_hash: dict[str, list[str]] = defaultdict(list)
    for path in paths:
        if path.is_file():
            relative = path.relative_to(ROOT).as_posix()
            by_hash[sha256(path)].append(relative)

    duplicate_groups = [
        {"sha256": digest, "paths": sorted(group)}
        for digest, group in sorted(by_hash.items())
        if len(group) > 1
    ]
    duplicate_docs = [
        group
        for group in duplicate_groups
        if any(path.casefold().endswith((".md", ".rst", ".txt")) for path in group["paths"])
    ]

    report = {
        "schema_version": 1,
        "source_commit": git("rev-parse", "HEAD"),
        "tracked_files_scanned": len(paths),
        "duplicate_payload_groups": len(duplicate_groups),
        "duplicate_payload_records": sum(len(group["paths"]) for group in duplicate_groups),
        "duplicate_documentation_groups": len(duplicate_docs),
        "duplicate_groups": duplicate_groups,
        "duplicate_documentation_groups_detail": duplicate_docs,
        "disposition": "No duplicate evidence or source was deleted; exact duplicates require human disposition.",
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    csv_output = ROOT / "reports" / "DUPLICATE_FILES.csv"
    with csv_output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=("sha256", "path", "classification"),
            lineterminator="\n",
        )
        writer.writeheader()
        for group in duplicate_groups:
            for path in group["paths"]:
                writer.writerow(
                    {
                        "sha256": group["sha256"],
                        "path": path,
                        "classification": (
                            "duplicate-documentation"
                            if path.casefold().endswith((".md", ".rst", ".txt"))
                            else "duplicate-payload"
                        ),
                    }
                )
    print(
        f"Wrote {OUTPUT.relative_to(ROOT)} and "
        f"{csv_output.relative_to(ROOT)}: "
        f"{len(duplicate_groups)} duplicate payload groups"
    )


if __name__ == "__main__":
    main()
