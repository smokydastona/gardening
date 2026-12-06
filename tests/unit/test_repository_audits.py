"""Tests for machine-readable repository audit outputs."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_dependency_and_redundancy_audits_are_complete() -> None:
    subprocess.run(
        [sys.executable, "scripts/validation/build_dependency_graph.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )
    subprocess.run(
        [sys.executable, "scripts/validation/redundancy_audit.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
        text=True,
    )

    graph = json.loads((ROOT / "reports" / "DEPENDENCY_GRAPH.json").read_text(encoding="utf-8"))
    redundancy = json.loads(
        (ROOT / "reports" / "REDUNDANCY_AUDIT.json").read_text(encoding="utf-8")
    )

    assert graph["source_commit"]
    assert not graph["source_commit"].endswith("\n")
    assert graph["node_count"] == graph["tracked_file_count"]
    assert graph["reference_count"] >= 1
    assert redundancy["source_commit"]
    assert not redundancy["source_commit"].endswith("\n")
    assert redundancy["tracked_files_scanned"] >= 1
    assert isinstance(redundancy["duplicate_groups"], list)
