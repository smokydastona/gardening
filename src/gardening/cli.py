from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
from pathlib import Path
from typing import Sequence

from gardening.assets import audit_assets, pending_review
from gardening.config import find_repository_root
from gardening.edition.coverage import write_coverage, write_templates
from gardening.edition.gate import validate_publish
from gardening.edition.prompts import generate_prompts
from gardening.illustrations import commands as illustration_commands_module
from gardening.research import relay
from gardening.research.archive import archive_source, validate_archive
from gardening.research.campaign_report import export_reports
from gardening.research.capture import capture_source, write_source_record
from gardening.research.client import ResearchClient
from gardening.research.gbif import collect_gbif_candidates, write_candidate_report
from gardening.verification.dashboard import write_dashboard
from gardening.verification.engine import (
    VerificationInputError,
    build_verification_report,
    write_verification_report,
)

LOGGER = logging.getLogger("gardening")


def _research_assess(repository: Path) -> int:
    report = export_reports(repository)
    print(
        "Assessed "
        f"{report['plant_count']} plants: Tier 1={report['tier_1']}, "
        f"Tier 2={report['tier_2']}, Tier 3={report['tier_3']}; "
        f"legacy review required={report['legacy_review_required']}; "
        f"illustration-eligible={report['evidence_eligible']}."
    )
    return 0


def _research_capture(args: argparse.Namespace) -> int:
    cache_dir = args.repo / "build" / "research" / "http-cache"
    if args.render:
        from gardening.research.browser import BrowserResearchClient

        client = BrowserResearchClient(cache_dir, record_locator=args.locator)
    else:
        client = ResearchClient(cache_dir)
    output = args.output or (
        args.repo / "build" / "research" / "source-captures" / f"{args.source_id}.json"
    )
    if not output.is_absolute():
        output = args.repo / output
    try:
        record = capture_source(
            args.repo,
            client,
            source_id=args.source_id,
            title=args.title,
            url=args.url,
            record_locator=args.locator,
            offline=args.offline,
        )
        write_source_record(output, record)
    except (RuntimeError, ValueError, OSError) as error:
        LOGGER.error("Source capture failed: %s", error)
        return 2
    print(output.relative_to(args.repo) if args.repo in output.parents else output)
    return 0


def _research_archive_add(args: argparse.Namespace) -> int:
    record_path = args.record if args.record.is_absolute() else args.repo / args.record
    try:
        source = json.loads(record_path.read_text(encoding="utf-8"))
        entry = archive_source(args.repo, source, {
            "redistribution_permitted": True,
            "license": args.license,
            "license_url": args.license_url,
            "attribution": args.attribution,
            "basis": args.rights_basis,
        })
    except (OSError, ValueError) as error:
        LOGGER.error("Research archive promotion failed: %s", error)
        return 2
    print(json.dumps(entry["source"], indent=2, ensure_ascii=False))
    return 0


def _research_archive_list(args: argparse.Namespace) -> int:
    try:
        records = validate_archive(args.repo)
        if args.source_id:
            records = [record for record in records if record["source"]["source_id"] == args.source_id]
            if not records:
                raise ValueError(f"No archived source matches {args.source_id}")
    except (OSError, ValueError) as error:
        LOGGER.error("Research archive validation failed: %s", error)
        return 2
    print(json.dumps(records, indent=2, ensure_ascii=False))
    return 0


def _run(repository: Path, *command: str) -> int:
    try:
        result = subprocess.run([sys.executable, *command], cwd=repository, check=False)
    except OSError as error:
        LOGGER.error("Unable to run %s: %s", command[0], error)
        return 2
    return result.returncode


def _pipeline(*commands: tuple[str, ...]) -> int:
    def run(args: argparse.Namespace) -> int:
        for command in commands:
            result = _run(args.repo, *command, *getattr(args, "extra", []))
            if result:
                return result
        return 0

    return run


def _external_command(
    parser: argparse.ArgumentParser,
    *commands: tuple[str, ...],
    forward_args: bool = False,
) -> None:
    if forward_args:
        parser.add_argument(
            "extra",
            nargs=argparse.REMAINDER,
            help="Additional arguments forwarded to the underlying command",
        )
    parser.set_defaults(handler=_pipeline(*commands))


def _show_asset_audit(repository: Path, kind: str) -> int:
    audit = audit_assets(repository, kind)
    print(
        f"{kind.title()} assets: {audit.record_count} records; "
        f"{audit.checked_files} checksummed files; {audit.approved_count} approved."
    )
    for warning in audit.warnings:
        print(f"WARNING: {warning}", file=sys.stderr)
    for error in audit.errors:
        print(f"ERROR: {error}", file=sys.stderr)
    return audit.exit_code


def _run_verification_audit(repository: Path, output: Path | None, require_ready: bool) -> int:
    try:
        report = build_verification_report(repository)
        if output is None:
            print(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True))
        else:
            write_verification_report(report, output)
            print(f"Wrote {output}; release decision: {report['readiness']['decision']}.")
    except (OSError, ValueError, VerificationInputError) as error:
        LOGGER.error("Verification audit failed: %s", error)
        return 2
    if report["readiness"]["errors"]:
        return 1
    if require_ready and report["readiness"]["decision"] != "READY":
        LOGGER.error("Release requirements remain unmet.")
        return 1
    return 0


def _run_automation_dashboard(repository: Path) -> int:
    try:
        report = write_dashboard(repository)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("Automation dashboard failed: %s", error)
        return 2
    counts = report["human_review_backlog"]["record_counts"]
    print(
        "Wrote reports/AUTOMATION_DASHBOARD.json and .md; "
        f"plant Tier 1/2={report['metrics']['plants']['automatically_evidence_eligible']}, "
        f"unresolved calendar={counts['calendar_entries']}, "
        f"PDF pages without human inspection={counts['pdf_pages_without_human_inspection']}, "
        f"related reports current={report['report_snapshot']['reports_current']}/"
        f"{report['report_snapshot']['reports_checked']}."
    )
    for path in report["report_snapshot"]["stale_or_missing_reports"]:
        print(f"STALE OR MISSING REPORT: {path}", file=sys.stderr)
    return int(report["report_snapshot"]["reports_stale_or_missing"] > 0)


def _run_claim_matrix(repository: Path) -> int:
    from gardening.verification import claim_matrix

    try:
        output = claim_matrix.write_matrix(repository)
        claim_matrix.write_packets(repository)
        summary = claim_matrix.summarize(claim_matrix.build_matrix(repository))
    except (OSError, KeyError, claim_matrix.ClaimMatrixError) as error:
        LOGGER.error("Claim matrix failed: %s", error)
        return 2
    print(f"Wrote {output.relative_to(repository)}; plant outcomes: {summary}")
    return 0


def _run_gbif_taxonomy(
    repository: Path,
    output: Path,
    cache_directory: Path,
    plant_id: str | None,
    delay_seconds: float,
    timeout: float,
) -> int:
    try:
        report = collect_gbif_candidates(
            repository,
            cache_directory=cache_directory,
            plant_id=plant_id,
            delay_seconds=delay_seconds,
            timeout=timeout,
        )
        write_candidate_report(report, output)
    except (OSError, ValueError) as error:
        LOGGER.error("GBIF candidate collection failed: %s", error)
        return 2
    counts: dict[str, int] = {}
    for row in report["results"]:
        status = row["candidate"]["fetch_status"]
        counts[status] = counts.get(status, 0) + 1
    print(
        f"Wrote {output}; collected {len(report['results'])} GBIF name candidate(s) "
        f"using {report['network_requests']} network request(s); statuses={counts}. "
        "Candidates remain unverified and require human review."
    )
    unavailable = {
        "ACCESS_DENIED",
        "TEMPORARILY_UNAVAILABLE",
        "UNREACHABLE",
        "UNKNOWN",
    }
    return int(any(status in unavailable for status in counts))


def _repository_path(repository: Path, path: Path) -> Path:
    return path if path.is_absolute() else repository / path


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="gardening",
        description="Validate, review, build, and publish the Errington gardening reference.",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=None,
        help="Repository checkout (defaults to the checkout containing this package)",
    )
    parser.add_argument("--verbose", action="store_true", help="Enable diagnostic logging")
    commands = parser.add_subparsers(dest="group", required=True)

    validate = commands.add_parser("validate", help="Validate sources and records")
    _external_command(validate, ("validate_pipeline.py",), forward_args=True)

    commands.add_parser(
        "reconcile-plan",
        help="Reconcile the 125-entry historical master plan with the registry (report only)",
    ).set_defaults(handler=_reconcile_plan)
    commands.add_parser(
        "audit-calendar",
        help="Layered mechanical audit of the 359 calendar entries (report only; source untouched)",
    ).set_defaults(handler=_audit_calendar)
    commands.add_parser(
        "reconstruct-calendar-transcriptions",
        help="Apply hash-bound preliminary source-page corrections to a separate calendar view",
    ).set_defaults(handler=_reconstruct_calendar_transcriptions)
    commands.add_parser(
        "audit-climate",
        help="Compute station frost and climate statistics from retrieved ECCC data (report only)",
    ).set_defaults(handler=_audit_climate)
    visual_qa = commands.add_parser(
        "audit-visual-qa",
        help="Refresh the current PDF page inventory and validate hash-bound review records",
    )
    visual_qa.add_argument(
        "--require-ready",
        action="store_true",
        help="Exit non-zero unless every page has complete print-size human approval",
    )
    visual_qa.set_defaults(handler=lambda args: _audit_visual_qa(args.repo, args.require_ready))
    render_visual_qa = commands.add_parser(
        "render-visual-qa",
        help="Render every inventoried PDF page for print-scale visual review",
    )
    render_visual_qa.add_argument(
        "--dpi",
        type=int,
        default=300,
        help="Render resolution; must be at least 300 DPI",
    )
    render_visual_qa.set_defaults(handler=lambda args: _render_visual_qa(args.repo, args.dpi))
    hosted_ci = commands.add_parser(
        "audit-hosted-ci",
        help="Verify successful hosted workflow jobs for the current main commit",
    )
    hosted_ci.add_argument(
        "--require-ready",
        action="store_true",
        help="Exit non-zero unless all required workflows passed with at least one successful job",
    )
    hosted_ci.set_defaults(handler=lambda args: _audit_hosted_ci(args.repo, args.require_ready))
    test = commands.add_parser("test", help="Run the repository test suite")
    _external_command(test, ("-m", "pytest"), forward_args=True)

    verify = commands.add_parser("verify", help="Run structured scientific and release audits")
    verify_commands = verify.add_subparsers(dest="verification_command", required=True)
    audit_verification = verify_commands.add_parser(
        "audit", help="Audit evidence, statuses, assets, sources, and publications"
    )
    audit_verification.add_argument(
        "--output", type=Path, help="Write the deterministic JSON report to this path"
    )
    audit_verification.add_argument(
        "--require-ready",
        action="store_true",
        help="Exit non-zero unless all release dimensions are complete",
    )
    audit_verification.set_defaults(
        handler=lambda args: _run_verification_audit(args.repo, args.output, args.require_ready)
    )

    dashboard = verify_commands.add_parser(
        "dashboard", help="Generate measured automation coverage and targeted review backlog"
    )
    dashboard.set_defaults(handler=lambda args: _run_automation_dashboard(args.repo))

    claims = verify_commands.add_parser(
        "claims", help="Write the per-plant, per-category claim verification matrix"
    )
    claims.set_defaults(handler=lambda args: _run_claim_matrix(args.repo))

    research = commands.add_parser("research", help="Research evidence tools")
    research_commands = research.add_subparsers(dest="research_command", required=True)
    assessment = research_commands.add_parser(
        "assess", help="Assess dossier evidence into risk-based tiers and review queues"
    )
    assessment.set_defaults(handler=lambda args: _research_assess(args.repo))
    capture = research_commands.add_parser(
        "capture-source", help="Capture an exact approved institutional record with provenance"
    )
    capture.add_argument("--source-id", required=True)
    capture.add_argument("--title", required=True)
    capture.add_argument("--url", required=True)
    capture.add_argument("--locator", required=True)
    capture.add_argument("--output", type=Path)
    capture.add_argument("--offline", action="store_true",
                         help="Replay a hash-checked snapshot without network access.")
    capture.add_argument("--render", action="store_true",
                         help="Explicitly render a JavaScript page using optional Chromium.")
    capture.set_defaults(handler=_research_capture)
    archive = research_commands.add_parser("archive", help="Promote and verify permanent source assets")
    archive_commands = archive.add_subparsers(dest="archive_command", required=True)
    archive_add = archive_commands.add_parser("add", help="Archive a captured source with redistribution terms")
    archive_add.add_argument("--record", type=Path, required=True)
    archive_add.add_argument("--license", required=True)
    archive_add.add_argument("--license-url", required=True)
    archive_add.add_argument("--attribution", required=True)
    archive_add.add_argument("--rights-basis", required=True)
    archive_add.set_defaults(handler=_research_archive_add)
    archive_list = archive_commands.add_parser("list", help="Validate and list archived source versions")
    archive_list.add_argument("--source-id")
    archive_list.set_defaults(handler=_research_archive_list)
    _external_command(
        research_commands.add_parser("validate", help="Check candidate research links"),
        ("check_research_links.py",),
        forward_args=True,
    )
    taxonomy = research_commands.add_parser(
        "taxonomy", help="Collect unverified name-match candidates from GBIF"
    )
    taxonomy.add_argument("--provider", choices=("gbif",), default="gbif")
    taxonomy.add_argument("--plant-id", help="Limit lookup to one stable plant ID")
    taxonomy.add_argument(
        "--output",
        type=Path,
        default=Path("build/research/gbif_taxonomy_candidates.json"),
    )
    taxonomy.add_argument(
        "--cache-directory",
        type=Path,
        default=Path("build/research/gbif-cache"),
    )
    taxonomy.add_argument("--delay-seconds", type=float, default=1.0)
    taxonomy.add_argument("--timeout", type=float, default=20.0)
    taxonomy.set_defaults(
        handler=lambda args: _run_gbif_taxonomy(
            args.repo,
            _repository_path(args.repo, args.output),
            _repository_path(args.repo, args.cache_directory),
            args.plant_id,
            args.delay_seconds,
            args.timeout,
        )
    )

    relay_fetch = research_commands.add_parser(
        "relay-fetch",
        help="Fetch URLs directly, keeping raw bodies and metadata (runs on the relay runner)",
    )
    relay_fetch.add_argument("urls", nargs="*")
    relay_fetch.add_argument("--urls-file", type=Path)
    relay_fetch.add_argument("--output-dir", type=Path, default=Path("build/research/fetch"))
    relay_fetch.add_argument("--timeout", type=float, default=30.0)
    relay_fetch.set_defaults(handler=_relay_fetch)

    relay_parser = research_commands.add_parser(
        "relay", help="Run retrieval on GitHub Actions when direct network access fails"
    )
    relay_commands = relay_parser.add_subparsers(dest="relay_command", required=True)
    relay_common = argparse.ArgumentParser(add_help=False)
    relay_common.add_argument("--github-repo", help="owner/name (default: from git remote)")
    relay_common.add_argument("--output-dir", type=Path, default=Path("build/research/relay"))
    for name, job in (
        ("fetch", "fetch-urls"),
        ("taxonomy", "gbif-taxonomy"),
        ("validate", "research-validate"),
    ):
        sub = relay_commands.add_parser(
            name, parents=[relay_common], help=f"Dispatch the {job} relay job"
        )
        if name == "fetch":
            sub.add_argument("urls", nargs="+")
        else:
            sub.set_defaults(urls=[])
        sub.add_argument("--ref", default="main", help="Branch containing research-relay.yml")
        sub.add_argument("--timeout", type=float, default=1200)
        sub.add_argument("--no-wait", action="store_true")
        sub.set_defaults(job=job, handler=_relay_run)
    pull_parser = relay_commands.add_parser(
        "pull", parents=[relay_common], help="Download results of an earlier relay request"
    )
    pull_parser.add_argument("request_id")
    pull_parser.add_argument(
        "--legacy", action="store_true", help="Pull previously committed historical relay records"
    )
    pull_parser.set_defaults(handler=_relay_pull)

    calendar = commands.add_parser("calendar", help="Calendar validation")
    calendar_commands = calendar.add_subparsers(dest="calendar_command", required=True)
    _external_command(
        calendar_commands.add_parser("validate", help="Validate calendar source records"),
        ("validate_pipeline.py",),
        forward_args=True,
    )
    calendar_review = calendar_commands.add_parser(
        "review-audit", help="Generate and validate the per-entry calendar evidence register"
    )
    calendar_review.add_argument(
        "--require-ready",
        action="store_true",
        help="Exit non-zero unless every entry has complete evidence and publication approval",
    )
    calendar_review.set_defaults(
        handler=lambda args: _audit_calendar_review_register(args.repo, args.require_ready)
    )
    calendar_source_text = calendar_commands.add_parser(
        "source-text-audit", help="Compare calendar transcriptions with the source PDF text layer"
    )
    calendar_source_text.set_defaults(handler=_audit_calendar_source_text)

    illustrations = commands.add_parser("illustrations", help="Illustration workflow")
    illustration_commands = illustrations.add_subparsers(dest="illustration_command", required=True)
    audit = illustration_commands.add_parser("audit", help="Audit candidate checksums and IDs")
    audit.set_defaults(handler=lambda args: _show_asset_audit(args.repo, "plant"))
    generate = illustration_commands.add_parser(
        "generate", help="Generate an unapproved illustration candidate"
    )
    _external_command(generate, ("generate_illustrations.py", "generate"), forward_args=True)
    review = illustration_commands.add_parser(
        "review", help="List illustration records that still need human review"
    )
    review.add_argument("--plant", help="Filter by stable plant ID")
    review.set_defaults(handler=lambda args: _review_illustrations(args.repo, args.plant))

    illustration_commands_module.register(illustration_commands)

    figures = commands.add_parser("figures", help="Educational figure workflow")
    figure_commands = figures.add_subparsers(dest="figure_command", required=True)
    figure_audit = figure_commands.add_parser(
        "validate", help="Validate figure files, checksums, and source references"
    )
    figure_audit.set_defaults(handler=lambda args: _show_asset_audit(args.repo, "figure"))

    render = figure_commands.add_parser(
        "render", help="Render deterministic diagram candidates from JSON specs"
    )
    from gardening.illustrations.art_direction import available_styles

    render.add_argument("specs", nargs="*", type=Path)
    render.add_argument("--output-dir", type=Path, default=Path("educational_figures/diagrams"))
    render.add_argument("--style", choices=available_styles(), default="edwardian-watercolour")
    render.set_defaults(handler=_render_figures)

    edition = commands.add_parser("edition", help="Complete-edition gap registers and templates")
    edition_commands = edition.add_subparsers(dest="edition_command", required=True)
    edition_commands.add_parser(
        "coverage", help="Write plant-profile and photo gap registers to reports/"
    ).set_defaults(handler=lambda args: _write_edition(args.repo, write_coverage))
    edition_commands.add_parser(
        "templates", help="Write empty field-journal and reference-table templates"
    ).set_defaults(handler=lambda args: _write_edition(args.repo, write_templates))

    prompts = edition_commands.add_parser(
        "prompts", help="Write illustration prompts (candidates only) for the edition"
    )
    prompts.add_argument("--output", type=Path, default=Path("build/prompts"))
    prompts.add_argument("--plant", action="append", help="Limit to this plant ID (repeatable)")
    prompts.add_argument(
        "--allow-unverified",
        action="store_true",
        help="Also write prompts for plants whose taxonomy is unverified, marked as candidates",
    )
    prompts.set_defaults(
        handler=lambda args: _write_prompts(
            args.repo, _repository_path(args.repo, args.output), args.plant, args.allow_unverified
        )
    )

    gate = edition_commands.add_parser(
        "validate-publish", help="Fail unless the edition meets publication requirements"
    )
    gate.add_argument(
        "--plant",
        action="append",
        help="Check only this stable plant ID's records (repeatable; skips table and figure checks)",
    )
    gate.set_defaults(handler=lambda args: _validate_publish(args.repo, args.plant))

    publish = commands.add_parser("publish", help="Build one or more publications")
    publish_commands = publish.add_subparsers(dest="publication", required=True)
    _external_command(
        publish_commands.add_parser("encyclopedia", help="Build the encyclopedia PDF"),
        ("build_encyclopedia_outputs.py",),
        ("build_final_encyclopedia_pdf.py",),
        ("validate_pipeline.py", "--publication"),
    )
    for name in ("monthly", "directory"):
        _external_command(
            publish_commands.add_parser(
                name,
                help=f"Build {name} publication (the legacy builder also refreshes related PDFs)",
            ),
            ("build_publications.py",),
        )
    _external_command(
        publish_commands.add_parser("all", help="Build every publication"),
        ("build_all.py",),
    )

    reports = commands.add_parser("reports", help="Generate project status reports")
    report_commands = reports.add_subparsers(dest="report_command", required=True)
    _external_command(
        report_commands.add_parser("generate", help="Regenerate all status reports"),
        ("-m", "gardening.cli", "audit-visual-qa"),
        ("validate_pipeline.py", "--publication"),
        ("build_project_reports.py",),
        (
            "-m",
            "gardening.cli",
            "verify",
            "audit",
            "--output",
            "reports/VERIFICATION_AUDIT.json",
        ),
        ("-m", "gardening.cli", "verify", "claims"),
        ("generate_release_status.py",),
        ("-m", "gardening.cli", "verify", "dashboard"),
    )

    build = commands.add_parser("build", help="Build and validate project outputs")
    build_commands = build.add_subparsers(dest="build_command", required=True)
    _external_command(
        build_commands.add_parser("all", help="Run the complete reproducible build"),
        ("build_all.py",),
    )
    return parser


def _write_edition(repository: Path, writer) -> int:
    try:
        paths = writer(repository)
    except (OSError, KeyError) as error:
        LOGGER.error("Edition output failed: %s", error)
        return 2
    for path in paths:
        print(f"Wrote {path.relative_to(repository)}")
    return 0


def _write_prompts(
    repository: Path, output: Path, plants: list[str] | None, allow_unverified: bool
) -> int:
    try:
        count, blocked = generate_prompts(
            repository, output, set(plants) if plants else None, allow_unverified
        )
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("Prompt generation failed: %s", error)
        return 2
    print(f"Wrote {count} prompt(s) to {output}; images stay unapproved until human review.")
    if blocked:
        print(
            f"Skipped {len(blocked)} plant(s) with unverified taxonomy "
            "(use --allow-unverified for candidate-only prompts).",
            file=sys.stderr,
        )
    return 0


def _validate_publish(repository: Path, plants: list[str] | None = None) -> int:
    try:
        failures = validate_publish(repository, set(plants) if plants else None)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("Publication gate could not run: %s", error)
        return 2
    for failure in failures:
        print(f"FAIL: {failure}", file=sys.stderr)
    if failures:
        print(f"Publication gate failed with {len(failures)} issue(s).", file=sys.stderr)
        return 1
    print("Publication gate passed.")
    return 0


def _review_illustrations(repository: Path, plant_id: str | None) -> int:
    try:
        rows = pending_review(repository, plant_id)
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("Cannot load illustration review queue: %s", error)
        return 2
    if not rows:
        print("No illustration candidates match the requested review filter.")
        return 0
    for row in rows:
        print(
            f"{row.get('plant_id', '')}\t{row.get('display_name', '')}\t"
            f"{row.get('filename', '')}\t{row.get('review_status', '')}"
        )
    print(f"{len(rows)} candidate(s) require human review; none are approved by this command.")
    return 0


def _render_figures(args: argparse.Namespace) -> int:
    from gardening.figures.diagrams import DiagramError, render

    output = _repository_path(args.repo, args.output_dir)
    specs = args.specs or sorted((output / "specs").glob("*.json"))
    status = 0
    for spec_path in specs:
        try:
            payload = json.loads(Path(spec_path).read_text(encoding="utf-8"))
            if isinstance(payload, dict) and isinstance(payload.get("figures"), list):
                figure_specs = payload["figures"]
            else:
                figure_specs = payload if isinstance(payload, list) else [payload]
            for spec in figure_specs:
                filename = f"{spec['figure_id']}.png"
                sidecar = render(spec, output / filename, args.style)
                print(
                    f"Rendered {sidecar['file']} "
                    f"(sources_complete={sidecar['sources_complete']}; unapproved)"
                )
        except (DiagramError, OSError, ValueError, KeyError) as error:
            LOGGER.error("%s: %s", spec_path, error)
            status = 2
    return status


def _relay_fetch(args: argparse.Namespace) -> int:
    urls = list(args.urls)
    if args.urls_file:
        urls += relay.parse_urls(args.urls_file.read_text(encoding="utf-8"))
    urls = relay.parse_urls("\n".join(urls))
    if not urls:
        LOGGER.error("no URLs supplied")
        return 2
    index = relay.fetch_urls(urls, args.output_dir, args.timeout)
    failed = [r for r in index["results"] if r["fetch_status"] != "OK"]
    print(f"Fetched {len(urls) - len(failed)}/{len(urls)} URL(s) into {args.output_dir}")
    for row in failed:
        print(f"  FAILED {row['url']}: {row['error'] or row['http_status']}")
    return 0


def _relay_run(args: argparse.Namespace) -> int:
    try:
        repo = args.github_repo or relay.github_repository(args.repo)
        urls: list[str] = list(args.urls) if args.job == "fetch-urls" else []
        if args.job == "fetch-urls" and not urls:
            LOGGER.error("fetch-urls needs at least one URL")
            return 2
        request_id = relay.dispatch(repo, args.job, urls, ref=args.ref)
        print(f"Dispatched relay request {request_id} on {repo}@{args.ref}")
        if args.no_wait:
            print(f"Collect later with: gardening research relay pull {request_id}")
            return 0
        if not relay.wait_for_index(repo, request_id, timeout=args.timeout):
            LOGGER.error(
                "timed out; retry later with: gardening research relay pull %s", request_id
            )
            return 1
        return _relay_pull_id(repo, request_id, args.output_dir)
    except (RuntimeError, ValueError, OSError) as error:
        LOGGER.error("relay failed: %s", error)
        return 2


def _relay_pull_id(repo: str, request_id: str, output_dir: Path, *, legacy: bool = False) -> int:
    files = relay.pull(repo, request_id, output_dir / request_id, legacy=legacy)
    print(f"Pulled {len(files)} file(s) to {output_dir / request_id}")
    if not legacy:
        index = json.loads((output_dir / request_id / "index.json").read_text(encoding="utf-8"))
        failed = (
            index.get("exit_code", 0) != 0
            or any(item.get("fetch_status") != "OK" for item in index.get("results", []))
            or any(item.get("error") for item in index.get("samples", []))
        )
        if failed:
            LOGGER.error("relay retrieval reported failures; inspect the staged index")
            return 1
    return 0


def _relay_pull(args: argparse.Namespace) -> int:
    try:
        repo = args.github_repo or relay.github_repository(args.repo)
        return _relay_pull_id(repo, args.request_id, args.output_dir, legacy=args.legacy)
    except (RuntimeError, ValueError, OSError) as error:
        LOGGER.error("relay pull failed: %s", error)
        return 2


def _reconcile_plan(args: argparse.Namespace) -> int:
    from gardening.validation import plan_reconciliation

    try:
        result = plan_reconciliation.reconcile(args.repo)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("plan reconciliation failed: %s", error)
        return 2
    print(
        f"{result['plan_entries']} plan entries vs {result['registry_records']} registry records: "
        f"{result['unique_registry_records_matched']} matched, {len(result['registry_without_plan_entry'])} registry-only, "
        f"{len(result['plan_without_registry_match'])} plan entries unmatched. Report: {plan_reconciliation.OUT_MD}"
    )
    return 0


def _audit_climate(args: argparse.Namespace) -> int:
    from gardening.validation import climate_audit

    try:
        summary = climate_audit.build(args.repo)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("climate audit failed: %s", error)
        return 2
    print(
        f"{summary['stations']} stations inventoried, {summary['frost_rows']} frost rows, "
        f"{summary['summary_rows']} station-year rows (data retrieved {summary['as_of']})."
    )
    return 0


def _audit_calendar(args: argparse.Namespace) -> int:
    from gardening.validation import calendar_audit

    try:
        summary = calendar_audit.write(args.repo)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("calendar audit failed: %s", error)
        return 2
    print(
        f"{summary['entries']} entries, {summary['grouped_rows']} grouped rows ({summary['members']} members), "
        f"{summary['entries_with_any_flag']} flagged, {summary['reviewed']} reviewed, {summary['verified']} verified. "
        f"Report: {calendar_audit.OUT_DIR / 'CALENDAR_AUDIT.md'}"
    )
    return 0


def _reconstruct_calendar_transcriptions(args: argparse.Namespace) -> int:
    from gardening.validation import calendar_audit

    try:
        summary = calendar_audit.write_reconstructed_transcriptions(args.repo)
    except (OSError, KeyError, ValueError) as error:
        LOGGER.error("Calendar transcription reconstruction failed: %s", error)
        return 2
    print(
        f"{summary['entries']} original entries preserved; "
        f"{summary['preliminary_corrections']} preliminary image-checked corrections. "
        "No horticultural recommendations were verified."
    )
    return 0


def _audit_calendar_review_register(repository: Path, require_ready: bool) -> int:
    from gardening.validation import calendar_audit

    try:
        calendar_audit.write(repository)
        result = calendar_audit.validate_review_register(repository)
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("Calendar review register validation failed: %s", error)
        return 2
    summary = result["summary"]
    print(
        "Calendar review register: "
        f"{summary['entries']} entries; {summary['verified']} verified; "
        f"{summary['corrected']} corrected; {summary['rejected']} rejected; "
        f"{summary['unresolved']} unresolved; "
        f"{summary['approved_for_publication']} approved for publication; "
        f"{summary['missing_source_evidence']} missing source evidence; "
        f"{summary['missing_plant_identity']} unresolved plant identities; "
        f"{summary['unsupported_claims']} unsupported claims; "
        f"{summary['incomplete_reviews']} incomplete reviews."
    )
    for error in result["errors"]:
        print(f"ERROR: {error}", file=sys.stderr)
    if result["errors"]:
        return 2
    if require_ready and not summary["ready"]:
        LOGGER.error("Calendar evidence and approval requirements remain unmet.")
        return 1
    return 0


def _audit_calendar_source_text(args: argparse.Namespace) -> int:
    from gardening.validation import calendar_audit

    try:
        summary = calendar_audit.write_source_text_audit(args.repo)
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("Calendar source text audit failed: %s", error)
        return 2
    print(
        f"Calendar source text: {summary['entries']} entries; {summary['matched']} matched; "
        f"{summary['requires_page_review']} require page-image review. "
        f"Report: {calendar_audit.OUT_DIR / 'CALENDAR_SOURCE_TEXT_CHECK.csv'}"
    )
    return 0


def _audit_visual_qa(repository: Path, require_ready: bool) -> int:
    from gardening.validation import visual_qa

    try:
        visual_qa.write_report(repository)
        result = visual_qa.validate_report(repository)
    except (OSError, ValueError) as error:
        LOGGER.error("PDF visual QA inventory failed: %s", error)
        return 2
    summary = result["summary"]
    print(
        f"PDF visual QA inventory: {summary['publications']} publications, "
        f"{summary['pages']} pages, {summary['pages_inspected']} inspected."
    )
    for error in result["errors"]:
        print(f"ERROR: {error}", file=sys.stderr)
    if result["errors"]:
        return 2
    if require_ready and not summary["ready"]:
        LOGGER.error("Print-size page inspection and approval remain incomplete.")
        return 1
    return 0


def _render_visual_qa(repository: Path, dpi: int) -> int:
    from gardening.validation import visual_qa

    try:
        summary = visual_qa.render_pages(repository, dpi=dpi)
    except (OSError, ValueError) as error:
        LOGGER.error("PDF QA rendering failed: %s", error)
        return 2
    print(
        f"Rendered {summary['pages_rendered']} pages across {summary['publications']} PDFs "
        f"at {summary['dpi']} DPI. Pages remain uninspected until a reviewer records findings."
    )
    return 0


def _audit_hosted_ci(repository: Path, require_ready: bool) -> int:
    from gardening.validation import hosted_ci

    try:
        report = hosted_ci.write_report(repository)
        result = hosted_ci.validate_report(repository)
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        LOGGER.error("Hosted CI audit failed: %s", error)
        return 2
    for name in hosted_ci.REQUIRED_WORKFLOWS:
        workflow = report["workflows"][name]
        status = "PASS" if workflow["passed"] else "NOT PASSED"
        print(
            f"{name}: {status}; run={workflow['run_id']}; "
            f"conclusion={workflow['conclusion']}; jobs={workflow['job_count']}."
        )
    for error in result["errors"]:
        print(f"BLOCKER: {error}", file=sys.stderr)
    if require_ready and not result["ready"]:
        LOGGER.error("Hosted CI evidence is incomplete or failed.")
        return 1
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s: %(message)s",
    )
    try:
        args.repo = (args.repo or find_repository_root()).resolve()
    except FileNotFoundError as error:
        parser.error(str(error))
    return args.handler(args)


if __name__ == "__main__":
    raise SystemExit(main())
