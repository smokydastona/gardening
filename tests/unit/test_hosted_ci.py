from __future__ import annotations

import json

from gardening.validation import hosted_ci


def _successful_run(head_sha: str) -> dict:
    return {
        "databaseId": 123,
        "headSha": head_sha,
        "status": "completed",
        "conclusion": "success",
        "details": {
            "headSha": head_sha,
            "status": "completed",
            "conclusion": "success",
            "jobs": [{"name": "tests", "status": "completed", "conclusion": "success"}],
        },
    }


def test_hosted_ci_requires_successful_nonempty_jobs_for_all_required_workflows():
    good = {name: _successful_run("abc123") for name in hosted_ci.REQUIRED_WORKFLOWS}
    assert hosted_ci.evaluate_workflows("main", "abc123", good)["ready"] is True

    action_required = dict(good)
    action_required["Build Encyclopedia"] = {
        **_successful_run("abc123"),
        "details": {
            "headSha": "abc123",
            "status": "completed",
            "conclusion": "action_required",
            "jobs": [],
        },
    }
    result = hosted_ci.evaluate_workflows("main", "abc123", action_required)
    assert result["ready"] is False
    assert result["workflows"]["Build Encyclopedia"]["passed"] is False
    assert result["workflows"]["Build Encyclopedia"]["job_count"] == 0


def test_hosted_ci_rejects_one_failed_job_even_when_run_conclusion_says_success():
    runs = {name: _successful_run("abc123") for name in hosted_ci.REQUIRED_WORKFLOWS}
    runs["CPU CI"]["details"]["jobs"].append(
        {"name": "evidence", "status": "completed", "conclusion": "failure"}
    )

    result = hosted_ci.evaluate_workflows("main", "abc123", runs)

    assert result["ready"] is False
    assert result["workflows"]["CPU CI"]["conclusion"] == "success"
    assert result["workflows"]["CPU CI"]["passed"] is False


def test_hosted_ci_does_not_accept_job_evidence_for_another_commit():
    runs = {name: _successful_run("current") for name in hosted_ci.REQUIRED_WORKFLOWS}
    runs["CPU CI"]["details"]["headSha"] = "other"

    result = hosted_ci.evaluate_workflows("main", "current", runs)
    assert result["ready"] is False
    assert not result["workflows"]["CPU CI"]["passed"]


def test_hosted_ci_report_must_match_current_main_commit(tmp_path, monkeypatch):
    monkeypatch.setattr(
        hosted_ci,
        "_git_state",
        lambda root, *, ignore_status_report=False: ("main", "current", ignore_status_report),
    )
    workflows = {
        name: hosted_ci._workflow_result(
            _successful_run("current"), _successful_run("current")["details"]
        )
        for name in hosted_ci.REQUIRED_WORKFLOWS
    }
    report_path = tmp_path / hosted_ci.OUT_PATH
    report_path.parent.mkdir(parents=True)
    report_path.write_text(
        json.dumps(
            {
                "branch": "main",
                "head_sha": "stale",
                "workflows": workflows,
            }
        )
    )

    result = hosted_ci.validate_report(tmp_path)

    assert result["ready"] is False
    assert any(
        "does not apply to the current branch and commit" in error for error in result["errors"]
    )


def test_hosted_ci_report_validation_ignores_only_its_generated_status_file(tmp_path, monkeypatch):
    observed = {}

    def git_state(root, *, ignore_status_report=False):
        observed["ignore_status_report"] = ignore_status_report
        return "main", "current", ignore_status_report

    monkeypatch.setattr(hosted_ci, "_git_state", git_state)
    workflows = {
        name: hosted_ci._workflow_result(
            _successful_run("current"), _successful_run("current")["details"]
        )
        for name in hosted_ci.REQUIRED_WORKFLOWS
    }
    report_path = tmp_path / hosted_ci.OUT_PATH
    report_path.parent.mkdir(parents=True)
    report_path.write_text(
        json.dumps({"branch": "main", "head_sha": "current", "workflows": workflows})
    )

    result = hosted_ci.validate_report(tmp_path)

    assert result["ready"] is True
    assert observed["ignore_status_report"] is True


def test_project_status_requires_exact_valid_ci_and_complete_asset_approvals(tmp_path, monkeypatch):
    from gardening.reporting import repository_inventory

    monkeypatch.setattr(repository_inventory.visual_qa, "PUBLICATIONS", ())
    inventory = repository_inventory.build_inventory(tmp_path)
    inventory["repository"].update(branch="main", commit_sha="current", worktree_dirty=False)
    inventory["counts"].update(
        botanical_asset_manifest_records=137,
        botanical_asset_approved=1,
        educational_figures=57,
        educational_figures_approved=1,
    )
    report_path = tmp_path / hosted_ci.OUT_PATH
    report_path.parent.mkdir(parents=True)
    runs = {name: _successful_run("current") for name in hosted_ci.REQUIRED_WORKFLOWS}
    report_path.write_text(json.dumps(hosted_ci.evaluate_workflows("main", "current", runs)))

    status = repository_inventory.render_project_status(tmp_path, inventory)
    assert "Latest hosted CI:** PASS — commit `current`" in status
    assert "**PENDING:** Botanical illustration review and approval" in status
    assert "**PENDING:** Educational figure review and approval" in status
    assert "| Approved botanical illustrations | 1 / 137 | NOT APPROVED |" in status
    assert "| Approved educational figures | 1 / 57 | NOT APPROVED |" in status

    inventory["repository"]["worktree_dirty"] = True
    assert "Latest hosted CI:** NOT VERIFIED" in (
        repository_inventory.render_project_status(tmp_path, inventory)
    )
    inventory["repository"]["worktree_dirty"] = False
    runs["CPU CI"]["details"]["conclusion"] = "action_required"
    runs["CPU CI"]["details"]["jobs"] = []
    report_path.write_text(json.dumps(hosted_ci.evaluate_workflows("main", "current", runs)))
    assert "Latest hosted CI:** NOT VERIFIED" in (
        repository_inventory.render_project_status(tmp_path, inventory)
    )
    inventory["repository"]["commit_sha"] = "newer"
    assert "Latest hosted CI:** NOT VERIFIED" in (
        repository_inventory.render_project_status(tmp_path, inventory)
    )
