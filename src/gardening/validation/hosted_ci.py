"""Verify that required GitHub Actions workflows actually ran successfully for HEAD."""

from __future__ import annotations

import json
import subprocess
from datetime import datetime, timezone
from pathlib import Path

OUT_PATH = Path("build") / "hosted_ci" / "HOSTED_CI_STATUS.json"
REQUIRED_WORKFLOWS = (
    "CPU CI",
    "Build Encyclopedia",
    "Auto-rebuild deliverables",
)


def _command(root: Path, *args: str) -> str:
    result = subprocess.run(args, cwd=root, check=True, capture_output=True, text=True)
    return result.stdout.strip()


def _git_state(root: Path, *, ignore_status_report: bool = False) -> tuple[str, str, bool]:
    branch = _command(root, "git", "branch", "--show-current")
    head_sha = _command(root, "git", "rev-parse", "HEAD")
    status_command = ["git", "status", "--porcelain", "--untracked-files=all"]
    if ignore_status_report:
        status_command.extend(["--", ".", f":(exclude){OUT_PATH.as_posix()}"])
    worktree_clean = not _command(root, *status_command)
    return branch, head_sha, worktree_clean


def _workflow_result(run: dict, details: dict | None) -> dict:
    if details is None:
        return {
            "run_id": run.get("databaseId"),
            "head_sha": run.get("headSha"),
            "status": run.get("status", "unknown"),
            "conclusion": run.get("conclusion"),
            "job_count": 0,
            "jobs": [],
            "passed": False,
            "reason": "No job details available.",
        }
    jobs = details.get("jobs", [])
    successful = (
        details.get("status") == "completed"
        and details.get("conclusion") == "success"
        and bool(jobs)
        and all(
            job.get("status") == "completed" and job.get("conclusion") == "success" for job in jobs
        )
    )
    job_results = [
        {
            "name": job.get("name"),
            "status": job.get("status"),
            "conclusion": job.get("conclusion"),
        }
        for job in jobs
    ]
    return {
        "run_id": run.get("databaseId"),
        "head_sha": details.get("headSha", run.get("headSha")),
        "status": details.get("status"),
        "conclusion": details.get("conclusion"),
        "job_count": len(jobs),
        "jobs": job_results,
        "passed": successful,
        "reason": (
            "All jobs completed successfully."
            if successful
            else "A completed success conclusion and at least one successful job are required."
        ),
    }


def evaluate_workflows(
    branch: str,
    head_sha: str,
    runs_by_name: dict[str, dict | None],
) -> dict:
    workflows = {}
    for name in REQUIRED_WORKFLOWS:
        run = runs_by_name.get(name)
        if run is None:
            workflows[name] = {
                "run_id": None,
                "head_sha": head_sha,
                "status": "not_found",
                "conclusion": None,
                "job_count": 0,
                "jobs": [],
                "passed": False,
                "reason": "No run exists for this workflow at the current commit.",
            }
        else:
            workflows[name] = _workflow_result(run, run.get("details"))
            if workflows[name]["head_sha"] != head_sha:
                workflows[name]["passed"] = False
                workflows[name]["reason"] = "Workflow job evidence is for a different commit."
    return {
        "branch": branch,
        "head_sha": head_sha,
        "required_workflows": list(REQUIRED_WORKFLOWS),
        "ready": branch == "main" and all(workflows[name]["passed"] for name in REQUIRED_WORKFLOWS),
        "workflows": workflows,
    }


def audit(root: Path) -> dict:
    branch, head_sha, worktree_clean = _git_state(root, ignore_status_report=True)
    if branch != "main":
        raise ValueError(f"Hosted release checks must run on main; current branch is {branch!r}.")
    if not worktree_clean:
        raise ValueError(
            "Commit or remove all non-ignored working-tree changes before checking CI."
        )
    listing = json.loads(
        _command(
            root,
            "gh",
            "run",
            "list",
            "--branch",
            branch,
            "--limit",
            "100",
            "--json",
            "databaseId,name,headSha,status,conclusion,createdAt",
        )
    )
    runs_by_name = {}
    for name in REQUIRED_WORKFLOWS:
        matches = [
            run for run in listing if run.get("name") == name and run.get("headSha") == head_sha
        ]
        if not matches:
            runs_by_name[name] = None
            continue
        run = matches[0]
        details = json.loads(
            _command(
                root,
                "gh",
                "run",
                "view",
                str(run["databaseId"]),
                "--json",
                "jobs,headSha,status,conclusion",
            )
        )
        runs_by_name[name] = {**run, "details": details}
    report = evaluate_workflows(branch, head_sha, runs_by_name)
    return {
        **report,
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


def validate_evidence(report: dict, branch: str, head_sha: str, worktree_clean: bool) -> dict:
    """Validate recorded run and job evidence for a specific clean checkout."""
    errors = []
    if branch != "main":
        errors.append(f"Hosted CI report is being checked on non-main branch {branch!r}.")
    if not worktree_clean:
        errors.append("Hosted CI report cannot certify a dirty working tree.")
    if report.get("branch") != branch or report.get("head_sha") != head_sha:
        errors.append("Hosted CI report does not apply to the current branch and commit.")
    workflows = report.get("workflows", {})
    for name in REQUIRED_WORKFLOWS:
        result = workflows.get(name)
        if result is None:
            errors.append(f"Missing hosted workflow result: {name}")
        elif not result.get("passed") or result.get("job_count", 0) < 1:
            errors.append(
                f"{name}: {result.get('reason') or 'workflow did not pass with at least one job'}"
            )
        elif (
            result.get("head_sha") != head_sha
            or result.get("status") != "completed"
            or result.get("conclusion") != "success"
            or len(result.get("jobs", [])) != result.get("job_count")
            or any(
                job.get("status") != "completed" or job.get("conclusion") != "success"
                for job in result.get("jobs", [])
            )
        ):
            errors.append(
                f"{name}: successful job evidence is incomplete or not for the current commit."
            )
    return {"errors": errors, "ready": not errors, "workflows": workflows}


def validate_report(root: Path) -> dict:
    path = root / OUT_PATH
    if not path.is_file():
        return {
            "errors": [f"Missing hosted CI status report: {OUT_PATH}"],
            "ready": False,
            "workflows": {},
        }
    report = json.loads(path.read_text(encoding="utf-8"))
    branch, head_sha, worktree_clean = _git_state(root, ignore_status_report=True)
    return validate_evidence(report, branch, head_sha, worktree_clean)


def write_report(root: Path) -> dict:
    report = audit(root)
    destination = root / OUT_PATH
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report
