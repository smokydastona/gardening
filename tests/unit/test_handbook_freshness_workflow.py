from __future__ import annotations

import os
import subprocess
from pathlib import Path

import yaml

from gardening.publishing.combined_pdf import COMPONENT_PDFS, PRIMARY_DELIVERABLE_PDF

ROOT = Path(__file__).resolve().parents[2]
PDFS = (PRIMARY_DELIVERABLE_PDF, *(filename for _, filename in COMPONENT_PDFS))


def _step(workflow: str, job: str, name: str) -> str:
    data = yaml.safe_load((ROOT / ".github/workflows" / workflow).read_text(encoding="utf-8"))
    return next(step["run"] for step in data["jobs"][job]["steps"] if step.get("name") == name)


def test_freshness_check_runs_on_main_pushes_pull_requests_and_merge_groups():
    data = yaml.safe_load(
        (ROOT / ".github/workflows/build-encyclopedia.yml").read_text(encoding="utf-8")
    )
    events = data.get("on", data.get(True))
    assert "main" in events["push"]["branches"]
    assert "main" in events["pull_request"]["branches"]
    assert "paths" not in events["pull_request"]
    assert "merge_group" in events
    assert data["jobs"]["build"]["name"] == "Handbook freshness"


def _git(directory: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(directory), *args],
        check=True,
        capture_output=True,
        text=True,
        env=_environment(),
    )
    return result.stdout.strip()


def _environment() -> dict[str, str]:
    return {
        "PATH": os.environ["PATH"],
        "HOME": os.environ.get("HOME", ""),
        "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_CONFIG_NOSYSTEM": "1",
        "GIT_AUTHOR_NAME": "Test",
        "GIT_AUTHOR_EMAIL": "test@example.invalid",
        "GIT_COMMITTER_NAME": "Test",
        "GIT_COMMITTER_EMAIL": "test@example.invalid",
    }


def _run(script: str, directory: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", "-e", "-c", script],
        cwd=directory,
        text=True,
        capture_output=True,
        env={**_environment(), "GITHUB_STEP_SUMMARY": str(directory / "summary.txt")},
    )


def test_freshness_gate_rejects_stale_or_missing_handbook_and_components(tmp_path: Path):
    _git(tmp_path, "init", "-q", "--initial-branch=main")
    for filename in PDFS:
        path = tmp_path / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"current")
    _git(tmp_path, "add", "--", *PDFS)
    _git(tmp_path, "commit", "-q", "-m", "Initial fixtures")
    script = _step("build-encyclopedia.yml", "build", "Require current committed handbook")

    assert _run(script, tmp_path).returncode == 0
    (tmp_path / PRIMARY_DELIVERABLE_PDF).write_bytes(b"stale")
    assert _run(script, tmp_path).returncode != 0
    _git(tmp_path, "add", PRIMARY_DELIVERABLE_PDF)
    assert _run(script, tmp_path).returncode != 0
    _git(tmp_path, "reset", "-q", "HEAD", "--", PRIMARY_DELIVERABLE_PDF)
    (tmp_path / PRIMARY_DELIVERABLE_PDF).write_bytes(b"current")
    (tmp_path / PDFS[1]).write_bytes(b"stale component")
    assert _run(script, tmp_path).returncode != 0
    (tmp_path / PDFS[1]).unlink()
    assert _run(script, tmp_path).returncode != 0


def test_auto_rebuild_publishes_only_pdfs_and_refuses_advanced_main(tmp_path: Path):
    origin = tmp_path / "origin.git"
    work = tmp_path / "work"
    other = tmp_path / "other"
    origin.mkdir()
    _git(origin, "init", "-q", "--bare", "--initial-branch=main")
    _git(tmp_path, "clone", "-q", str(origin), str(work))
    for filename in PDFS:
        path = work / filename
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"original")
    _git(work, "add", "--", *PDFS)
    _git(work, "commit", "-q", "-m", "Initial fixtures")
    _git(work, "push", "-q", "origin", "HEAD:main")
    script = _step("auto-rebuild-deliverables.yml", "rebuild", "Commit rebuilt PDFs when they changed")

    (work / PRIMARY_DELIVERABLE_PDF).write_bytes(b"rebuilt")
    (work / "unrelated.txt").write_text("do not commit", encoding="utf-8")
    assert _run(script, work).returncode == 0
    assert _git(origin, "show", f"main:{PRIMARY_DELIVERABLE_PDF}") == "rebuilt"
    assert "unrelated.txt" not in _git(origin, "ls-tree", "-r", "--name-only", "main")

    _git(tmp_path, "clone", "-q", str(origin), str(other))
    (other / "new-source.txt").write_text("newer source", encoding="utf-8")
    _git(other, "add", "new-source.txt")
    _git(other, "commit", "-q", "-m", "Advance main")
    _git(other, "push", "-q", "origin", "HEAD:main")
    newest = _git(origin, "rev-parse", "main")
    old_work_head = _git(work, "rev-parse", "HEAD")
    (work / PRIMARY_DELIVERABLE_PDF).write_bytes(b"obsolete rebuild")

    result = _run(script, work)
    assert result.returncode != 0
    assert "main advanced" in result.stdout
    assert _git(origin, "rev-parse", "main") == newest
    assert _git(work, "rev-parse", "HEAD") == old_work_head
