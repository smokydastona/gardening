"""CLI handlers for the illustration production workflow."""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from gardening.illustrations import (
    acquisition,
    artifact_guard,
    audit,
    benchmark,
    gpu_jobs,
    gpu_notebooks,
    historical_acquisition,
    historical_review,
    manager,
    pilot,
    providers,
    reference_catalogue,
    reference_library,
    review_sheet,
)
from gardening.illustrations.annotate import AnnotationError, annotate_file
from gardening.illustrations.art_direction import available_styles
from gardening.illustrations.evidence import load_evidence, read_registry
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.publication_gate import keyify
from gardening.illustrations.quality import inspect_image

LOGGER = logging.getLogger("gardening")


def _providers(args: argparse.Namespace) -> int:
    for (provider, model), spec in sorted(providers.REGISTRY.items()):
        caps = spec.capabilities
        print(
            f"{provider}\t{model}\t{spec.doc_status}\trefs<={caps.reference_images}\t"
            f"portrait={','.join(caps.portrait_sizes)}\t{caps.notes}"
        )
    print(
        f"comfyui\tworkflow\tuser-supplied workflow JSON\nSource snapshot: {providers.DOCS_SNAPSHOT} ({providers.DOCS_RETRIEVED})"
    )
    print(
        "Recommended defaults are documented-capability choices, not measured rankings; run the pilot to compare."
    )
    return 0


def _library(args: argparse.Namespace) -> int:
    rows = manager.library_status(args.repo)
    counts: dict[str, int] = {}
    for row in rows:
        counts[row["status"]] = counts.get(row["status"], 0) + 1
        if args.status and row["status"] != args.status:
            continue
        print(f"{row['plant_id']}\t{row['category']}\t{row['status']}\t{row['blockers'][:90]}")
    print(f"{len(rows)} plants: {counts}")
    print(f"Wrote {manager.write_library_status(args.repo)}")
    return 0


def _row(args: argparse.Namespace) -> dict[str, str]:
    for row in read_registry(args.repo):
        if row["plant_id"] == args.plant:
            return row
    raise ValueError(f"unknown plant ID {args.plant}")


def _adapter(args: argparse.Namespace):
    model = args.model or providers.recommended(args.provider)
    if args.provider == "comfyui":
        if not args.workflow:
            raise ValueError("--workflow is required with the ComfyUI provider")
        options = {
            "workflow": args.workflow,
            "server": args.comfyui_server,
            "manifest": getattr(args, "model_manifest", None),
            "models_dir": getattr(args, "models_dir", None),
        }
    else:
        options = {}
    return providers.adapter_for(args.provider, model, **options), model


def _prompt(args: argparse.Namespace) -> int:
    try:
        row = _row(args)
        check = load_evidence(args.repo, row)
        if not check.eligible:
            print(f"Evidence incomplete for {row['plant_id']}:")
            for problem in check.problems:
                print(f"  - {problem}")
            return 1
        print(
            build_prompt(
                check.prompt_evidence,
                row["category"],
                row.get("subcategory", ""),
                style_id=args.style,
            )["prompt"]
        )
        return 0
    except ValueError as error:
        LOGGER.error("%s", error)
        return 2


def _batch(args: argparse.Namespace) -> int:
    try:
        if args.count < 1:
            raise ValueError("--count must be a positive integer")
        adapter, model = _adapter(args)
        size = args.size or providers.default_size(args.provider, model)
        providers.check_request(
            adapter.spec, providers.GenerationRequest("x", size=size, quality=args.quality)
        )
        rows = manager.select_plants(read_registry(args.repo), args.plant, args.category)
        if args.model_manifest and args.workflow:
            from gardening.illustrations import model_manifest

            workflow = json.loads(args.workflow.read_text(encoding="utf-8"))
            problems = model_manifest.check_workflow(
                workflow, args.workflow, model_manifest.load_manifest(args.model_manifest)
            )
            for problem in problems:
                print(f"MANIFEST {problem}")
            if problems:
                print("Workflow is not cleared by the model manifest; generation would be refused.")
                if args.dry_run:
                    return 2
        if args.dry_run:
            for row in rows:
                status, notes = manager.plant_status(args.repo, row)
                print(f"{row['plant_id']}\t{status}\t{'; '.join(notes[:2])}")
            print(
                f"Dry run: {adapter.provider}/{model} size={size} quality={args.quality}; no provider calls made."
            )
            return 0
        if args.exploratory:
            tally = manager.generate_exploratory(
                args.repo, rows, adapter, count=args.count, size=size, quality=args.quality
            )
            print(
                f"Exploratory batch finished: {tally}. Drafts are unverified and cannot be approved."
            )
            return 0 if not tally["failed"] else 1
        tally = manager.generate_candidates(
            args.repo,
            rows,
            adapter,
            count=args.count,
            size=size,
            quality=args.quality,
            style_reference=args.style_reference,
            style_id=args.style,
            force=args.force,
        )
        print(
            f"Batch finished: {tally}. Every candidate is pending human review; none is approved."
        )
        return 0 if not tally["failed"] else 1
    except KeyboardInterrupt:
        return 130
    except (providers.ProviderError, ValueError, OSError, KeyError) as error:
        LOGGER.error("%s", providers.redact(str(error)))
        return 2


def _transform(args: argparse.Namespace, operation: str) -> int:
    try:
        adapter, model = _adapter(args)
        size = args.size or providers.default_size(args.provider, model)
        output = manager.transform_candidate(
            args.repo,
            _row(args),
            args.candidate,
            args.output_candidate,
            adapter,
            operation=operation,
            size=size,
            quality=args.quality,
            instructions=getattr(args, "instructions", ""),
        )
        print(
            f"Wrote {operation} candidate {output}; source remains unchanged and output is pending review."
        )
        return 0
    except (providers.ProviderError, ValueError, OSError, KeyError) as error:
        LOGGER.error("%s", providers.redact(str(error)))
        return 2


def _inspect(args: argparse.Namespace) -> int:
    try:
        report = json.dumps(inspect_image(args.image), indent=2) + "\n"
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(report, encoding="utf-8")
            print(f"Wrote mechanical inspection report {args.output}")
        else:
            print(report, end="")
        return 0
    except (OSError, ValueError) as error:
        LOGGER.error("inspection failed: %s", error)
        return 2


def _compare(args: argparse.Namespace) -> int:
    if not args.reference:
        LOGGER.error("at least one --reference image is required")
        return 2
    try:
        from gardening.illustrations.quality import comparison_sheet

        print(comparison_sheet(args.candidate, args.reference, args.output, args.height))
        return 0
    except (OSError, ValueError) as error:
        LOGGER.error("comparison sheet failed: %s", error)
        return 2


def _annotate(args: argparse.Namespace) -> int:
    try:
        print(f"Wrote {annotate_file(args.master, args.spec, args.output)} (master left unchanged)")
        return 0
    except (AnnotationError, OSError, ValueError) as error:
        LOGGER.error("annotation failed: %s", error)
        return 2


def _reject(args: argparse.Namespace) -> int:
    try:
        row = _row(args)
        path = manager.reject_candidate(
            args.repo, keyify(row["display_name"]), args.candidate, args.reviewer, args.reason
        )
        print(f"Rejected and preserved at {path}")
        return 0
    except (ValueError, OSError) as error:
        LOGGER.error("%s", error)
        return 2


def _validate_evidence(args: argparse.Namespace) -> int:
    rows = audit.evidence_report(args.repo)
    eligible = sum(r["eligible_for_generation"] == "yes" for r in rows)
    print(
        f"{len(rows)} plants; {eligible} eligible for candidate generation; reports in {audit.EVIDENCE_CSV}"
    )
    if args.check_links:
        links = audit.check_source_links(args.repo)
        bad = [r for r in links if r["status"] != "ok"]
        print(
            f"{len(links)} source URLs checked; {len(bad)} not reachable or rejected. Report: {audit.SOURCE_LINKS_JSON}"
        )
    return 1 if args.require_eligible and not eligible else 0


def _audit_candidates(args: argparse.Namespace) -> int:
    results = audit.candidate_audit(args.repo, ocr=args.ocr)
    bad = [r for r in results if r["problems"]]
    print(
        f"{len(results)} candidates audited; {len(bad)} with integrity problems; all require botanical review. Report: {audit.CANDIDATE_JSON}"
    )
    return 1 if bad and args.strict else 0


def _review_sheet(args: argparse.Namespace) -> int:
    rows = review_sheet.build(args.repo)
    broken = sum(r["file_ok"] != "yes" for r in rows)
    print(
        f"Review sheet: {len(rows)} candidates, {broken} with file problems, 0 approved. Report: {review_sheet.OUTPUT}"
    )
    return 1 if broken else 0


def _audit_library(args: argparse.Namespace) -> int:
    rows = audit.library_audit(args.repo)
    bad = [r for r in rows if r["approval_problem"] or r["approved_sidecar"] == "MISSING"]
    print(
        f"{len(rows)} plants audited; {len(bad)} approved images with invalid approval. Report: {audit.LIBRARY_MD}"
    )
    return 1 if bad else 0


def _verify_artifact(args: argparse.Namespace) -> int:
    problems = artifact_guard.verify_artifact(args.directory)
    for problem in problems:
        print(f"REJECTED {problem}")
    print(f"Artifact check: {len(problems)} problem(s)")
    return 1 if problems else 0


def _benchmark(args: argparse.Namespace) -> int:
    try:
        rows = benchmark.run_benchmark(args.repo)
    except ValueError as error:
        LOGGER.error("%s", error)
        return 2
    benchmark.write_benchmark(args.repo, rows)
    print(
        f"Benchmark written ({sum(1 for r in rows if r['candidates'])} rows with generated candidates): {benchmark.OUT_MD}"
    )
    return 0


def _references_validate(args: argparse.Namespace) -> int:
    problems = reference_library.validate_library(args.repo)
    for problem in problems:
        print(f"PROBLEM {problem}")
    print(f"Historical reference library: {len(problems)} problem(s)")
    return 1 if problems else 0


def _historical_review(args: argparse.Namespace) -> int:
    summary = historical_review.build(args.repo, write=not args.check)
    for problem in summary["problems"]:
        print(f"PROBLEM {problem}")
    print(
        f"Historical review package: {summary['images']} images, {summary['unique_sha256']} unique, "
        f"{summary['exact_duplicate_groups']} exact-duplicate groups, {summary['near_duplicate_pairs']} near-duplicate pairs, "
        f"{summary['approved']} approved"
    )
    return 1 if summary["problems"] else 0


def _gpu_prepare(args: argparse.Namespace) -> int:
    try:
        request = gpu_jobs.prepare(
            args.repo,
            args.plant,
            style_id=args.style,
            count=args.count,
            size=args.size,
            steps=args.steps,
            manifest=args.model_manifest,
            write=not args.check,
        )
    except (gpu_jobs.JobError, ValueError, OSError) as error:
        print(f"STOPPED: no GPU job prepared. {providers.redact(str(error))}")
        return 1
    print(
        f"{'Checked' if args.check else 'Prepared'} {request['job_id']} ({len(request['images'])} image(s)); evidence and model clearance passed."
    )
    return 0


def _gpu_validate(args: argparse.Namespace) -> int:
    try:
        _, _, problems = gpu_jobs.validate_result(
            args.repo, args.results, manifest=args.model_manifest
        )
    except (gpu_jobs.JobError, ValueError, OSError) as error:
        problems = [str(error)]
    for problem in problems:
        print(f"PROBLEM {problem}")
    print(f"GPU result: {len(problems)} problem(s)")
    return 1 if problems else 0


def _gpu_ingest(args: argparse.Namespace) -> int:
    try:
        stored = gpu_jobs.ingest(args.repo, args.results, manifest=args.model_manifest)
    except (gpu_jobs.JobError, ValueError, OSError) as error:
        print(f"REFUSED: {providers.redact(str(error))}")
        return 1
    print(f"Ingested {len(stored)} candidate(s) as pending human review; none is approved.")
    return 0


def _gpu_status(args: argparse.Namespace) -> int:
    for row in gpu_jobs.status(args.repo):
        print(f"{row['job_id']}: {row['result']}")
    return 0


def _gpu_notebooks(args: argparse.Namespace) -> int:
    for path in gpu_notebooks.write_all(args.repo):
        print(f"Wrote {path}")
    return 0


def _references_acquire(args: argparse.Namespace) -> int:
    try:
        fetch = acquisition.cached_fetch(args.repo / "build/reference-cache")
        found = acquisition.search_commons(args.query, fetch, args.limit)
        for record in found:
            print(
                f"{record['title']}\t{record['license'] or 'NO LICENCE'}\tai_input={record['licence_ai_input']}\t{record['source_url']}"
            )
            if args.plant:
                outcome = acquisition.acquire(args.repo, args.plant, record, fetch, view=args.view)
                print(f"  -> {outcome['status']} (review queue; not a verified reference)")
        return 0
    except (OSError, ValueError) as error:
        LOGGER.error("acquisition failed: %s", providers.redact(str(error)))
        return 2


def _historical_acquire(args: argparse.Namespace) -> int:
    try:
        fetch = acquisition.cached_fetch(
            args.repo / "build/reference-cache", historical_acquisition.http_fetch
        )
        rows = historical_acquisition.search(
            args.query,
            year_from=args.year_from,
            year_to=args.year_to,
            limit=args.limit,
            fetch=lambda url, data=None: (
                fetch(url) if data is None else historical_acquisition.http_fetch(url, data)
            ),
        )
        for outcome in historical_acquisition.acquire(
            args.repo, rows, args.query, fetch, args.purpose
        ):
            print(f"{outcome['status']}\t{outcome['asset_id']}")
        return 0
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("historical acquisition failed: %s", providers.redact(str(error)))
        return 2


def _historical_promote(args: argparse.Namespace) -> int:
    try:
        print("Promoted to", historical_acquisition.promote(args.repo, args.id, args.verified_by))
        return 0
    except (OSError, ValueError) as error:
        LOGGER.error("%s", error)
        return 2


def _historical_verify(args: argparse.Namespace) -> int:
    problems = historical_acquisition.verify_artifact(args.directory)
    for problem in problems:
        print(f"REJECTED {problem}")
    print(f"Historical candidate artifact: {len(problems)} problem(s)")
    return 1 if problems else 0


def _catalogue_build(args: argparse.Namespace) -> int:
    entries = reference_catalogue.write_catalogue(args.repo)
    print(f"Reference catalogue: {len(entries)} entries; {reference_catalogue.OUT_HTML}")
    return 0


def _catalogue_search(args: argparse.Namespace) -> int:
    found = reference_catalogue.search(
        reference_catalogue.collect(args.repo),
        args.text,
        args.category or "",
        args.purpose or "",
        args.licence or "",
        {"yes": True, "no": False}.get(args.verified),
        args.min_width,
        args.min_height,
        args.period or "",
    )
    for e in found:
        print(
            f"{e['id']}\t{e['category']}\t{e['purpose']}\t{e['date']}\t{e['width']}x{e['height']}\t{e['verification'][:24]}\t{e['title'][:60]}"
        )
    print(f"{len(found)} match(es)")
    return 0


def _catalogue_export(args: argparse.Namespace) -> int:
    try:
        result = reference_catalogue.export_zip(
            args.repo, args.ids, args.out, args.include_unverified
        )
    except (OSError, ValueError) as error:
        LOGGER.error("%s", error)
        return 2
    print(
        f"Exported {len(result['exported'])} image(s) to {args.out}; skipped unverified: {len(result['skipped_unverified'])}"
    )
    return 0


def _pilot_preflight(args: argparse.Namespace) -> int:
    try:
        report = pilot.preflight(
            args.repo,
            args.plant,
            manifest=args.model_manifest,
            workflow=args.workflow,
            require_model=not args.skip_model,
        )
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("%s", error)
        return 2
    for check in report["checks"]:
        print(
            f"{'PASS' if check['ok'] else 'FAIL'}\t{check['name']}"
            + (f"\t{check['detail'][:120]}" if check["detail"] and not check["ok"] else "")
        )
    print("Pilot preflight passed." if report["ok"] else "Pilot STOPPED: nothing was generated.")
    return 0 if report["ok"] else 1


def _pilot_draft(args: argparse.Namespace) -> int:
    try:
        draft = pilot.draft_taxonomy(args.repo, args.plant)
        print(f"GBIF: {draft['gbif_match']}")
        for reason in draft["reconciliation_reasons"]:
            print(f"RECONCILE: {reason}")
        print(
            "UNVERIFIED draft written; a named person must verify identity before any dossier is completed."
        )
        if args.queue_commons:
            row = next(r for r in read_registry(args.repo) if r["plant_id"] == args.plant)
            fetch = acquisition.cached_fetch(args.repo / "build/reference-cache")
            for record in acquisition.search_commons(row["latin_name"], fetch, args.limit):
                outcome = acquisition.acquire(args.repo, row["display_name"], record, fetch)
                print(
                    f"{record['title']}\t{record['license'] or 'NO LICENCE'}\t{outcome['status']} (review queue; not verified)"
                )
        return 0
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("%s", providers.redact(str(error)))
        return 2


def _pilot_prompt(args: argparse.Namespace) -> int:
    try:
        record = pilot.locked_prompts(args.repo, args.plant)
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("%s", error)
        return 1
    for style, entry in record["styles"].items():
        print(f"{style}\tprompt sha256 {entry['prompt_sha256']}")
    return 0


def _pilot_run(args: argparse.Namespace) -> int:
    try:
        args.workflow = args.workflow or args.repo / pilot.DEFAULT_WORKFLOW
        args.model_manifest = args.model_manifest or args.repo / pilot.DEFAULT_MANIFEST
        report = pilot.preflight(
            args.repo, args.plant, manifest=args.model_manifest, workflow=args.workflow
        )
        if not report["ok"]:
            for check in report["checks"]:
                if not check["ok"]:
                    print(f"STOPPED: {check['name']} {check['detail'][:120]}")
            print("Nothing was generated.")
            return 1
        pilot.locked_prompts(args.repo, args.plant)
        row = next(r for r in read_registry(args.repo) if r["plant_id"] == args.plant)
        provider_args = argparse.Namespace(
            provider="comfyui",
            model=None,
            workflow=args.workflow,
            comfyui_server=args.comfyui_server,
            model_manifest=args.model_manifest,
            models_dir=args.models_dir,
        )
        adapter, model = _adapter(provider_args)
        size = args.size or providers.default_size("comfyui", model)
        failed = 0
        for style in pilot.PILOT_STYLES:
            tally = manager.generate_candidates(
                args.repo,
                [row],
                adapter,
                count=args.count,
                size=size,
                quality="high",
                style_id=style,
            )
            failed += tally["failed"]
        print("Pilot generation finished. Candidates are pending human review; none is approved.")
        try:
            print(f"Review package: {pilot.review_package(args.repo, args.plant)}")
        except ValueError as error:
            print(f"No review package: {error}")
        return 0 if not failed else 1
    except (providers.ProviderError, ValueError, OSError, KeyError) as error:
        LOGGER.error("%s", providers.redact(str(error)))
        return 2


def _pilot_review(args: argparse.Namespace) -> int:
    try:
        print(f"Wrote {pilot.review_package(args.repo, args.plant)}")
        return 0
    except (OSError, ValueError, KeyError) as error:
        LOGGER.error("%s", error)
        return 2


def register(commands: argparse._SubParsersAction) -> None:
    commands.add_parser(
        "providers", help="List image models and documented capabilities"
    ).set_defaults(handler=_providers)
    library = commands.add_parser("library", help="Show per-plant illustration status")
    library.add_argument("--status", choices=manager.STATUSES)
    library.set_defaults(handler=_library)
    prompt = commands.add_parser("prompt", help="Preview the evidence-built prompt for one plant")
    prompt.add_argument("plant")
    prompt.add_argument("--style", choices=available_styles(), default="edwardian-watercolour")
    prompt.set_defaults(handler=_prompt)

    batch = commands.add_parser("batch", help="Resumable candidate generation (never approves)")
    batch.add_argument("--provider", choices=("openai", "gemini", "comfyui"), required=True)
    batch.add_argument("--model")
    batch.add_argument("--workflow", type=Path, help="ComfyUI API-format workflow JSON")
    batch.add_argument(
        "--comfyui-server",
        default=os.environ.get("COMFYUI_SERVER", "http://127.0.0.1:8188"),
        help="ComfyUI server URL (default: COMFYUI_SERVER or localhost)",
    )
    batch.add_argument(
        "--model-manifest",
        type=Path,
        help="Require every ComfyUI model/node/workflow to match this manifest",
    )
    batch.add_argument(
        "--models-dir",
        type=Path,
        help="ComfyUI models directory whose files are hashed against the manifest",
    )
    batch.add_argument("--plant", action="append", help="Stable plant ID (repeatable)")
    batch.add_argument("--category", action="append")
    batch.add_argument("--count", type=int, default=1, help="Candidates per plant")
    batch.add_argument(
        "--size",
        help="OpenAI/ComfyUI WIDTHxHEIGHT or Gemini tier (default per model)",
    )
    batch.add_argument("--quality", default="high")
    batch.add_argument("--style-reference", type=Path)
    batch.add_argument("--style", choices=available_styles(), default="edwardian-watercolour")
    batch.add_argument(
        "--force",
        action="store_true",
        help="Also generate where approved art exists (never overwrites it)",
    )
    batch.add_argument("--dry-run", action="store_true")
    batch.add_argument(
        "--exploratory",
        action="store_true",
        help="Evidence-free unverified drafts in plant_illustrations/exploratory (never approvable)",
    )
    batch.set_defaults(handler=_batch)

    inspect = commands.add_parser("inspect", help="Mechanical screening of one image")
    inspect.add_argument("image", type=Path)
    inspect.add_argument("--output", type=Path, help="Optional JSON report destination")
    inspect.set_defaults(handler=_inspect)

    compare = commands.add_parser(
        "compare", help="Create a candidate/reference contact sheet for human review"
    )
    compare.add_argument("candidate", type=Path)
    compare.add_argument("output", type=Path)
    compare.add_argument("--reference", type=Path, action="append", default=[])
    compare.add_argument("--height", type=int, default=900)
    compare.set_defaults(handler=_compare)

    annotate = commands.add_parser("annotate", help="Render labels onto an unannotated master")
    annotate.add_argument("master", type=Path)
    annotate.add_argument("spec", type=Path)
    annotate.add_argument("output", type=Path)
    annotate.set_defaults(handler=_annotate)

    reject = commands.add_parser("reject", help="Reject a pending candidate and keep it for audit")
    reject.add_argument("plant")
    reject.add_argument("candidate")
    reject.add_argument("--reviewer", required=True)
    reject.add_argument("--reason", required=True)
    reject.set_defaults(handler=_reject)

    def add_processing_arguments(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("plant")
        parser.add_argument("candidate")
        parser.add_argument("output_candidate")
        parser.add_argument("--provider", choices=("openai", "gemini", "comfyui"), required=True)
        parser.add_argument("--model")
        parser.add_argument("--workflow", type=Path, help="ComfyUI API-format workflow JSON")
        parser.add_argument(
            "--comfyui-server",
            default=os.environ.get("COMFYUI_SERVER", "http://127.0.0.1:8188"),
        )
        parser.add_argument("--size")
        parser.add_argument("--quality", default="high")

    refine = commands.add_parser(
        "refine", help="Create a separate edited candidate from a pending image"
    )
    add_processing_arguments(refine)
    refine.add_argument("--instructions", required=True)
    refine.set_defaults(handler=lambda args: _transform(args, "refinement"))

    upscale = commands.add_parser(
        "upscale", help="Create a separate larger candidate from a pending image"
    )
    add_processing_arguments(upscale)
    upscale.set_defaults(handler=lambda args: _transform(args, "upscaling"))

    evidence = commands.add_parser(
        "validate-evidence",
        help="Validate every evidence dossier and write eligibility reports (no generation)",
    )
    evidence.add_argument(
        "--require-eligible", action="store_true", help="Exit non-zero when no plant is eligible"
    )
    evidence.add_argument(
        "--check-links",
        action="store_true",
        help="Also HEAD-check recorded https source URLs (needs network)",
    )
    evidence.set_defaults(handler=_validate_evidence)

    candidates = commands.add_parser(
        "audit-candidates",
        help="Integrity, mechanical and staleness audit of pending candidates (never approves)",
    )
    candidates.add_argument(
        "--ocr", action="store_true", help="Also OCR-scan for accidental lettering/watermarks"
    )
    candidates.add_argument(
        "--strict", action="store_true", help="Exit non-zero on integrity problems"
    )
    candidates.set_defaults(handler=_audit_candidates)

    commands.add_parser(
        "review-sheet", help="Write the blank per-candidate human review sheet (approves nothing)"
    ).set_defaults(handler=_review_sheet)
    commands.add_parser(
        "audit-library",
        help="Inventory, provenance and registry alignment of the illustration library",
    ).set_defaults(handler=_audit_library)
    guard = commands.add_parser(
        "verify-artifact", help="Validate an untrusted candidate artifact before publishing"
    )
    guard.add_argument("directory", type=Path)
    guard.set_defaults(handler=_verify_artifact)
    commands.add_parser(
        "benchmark", help="Write the pilot benchmark reports from existing candidates"
    ).set_defaults(handler=_benchmark)

    pil = commands.add_parser(
        "pilot", help="Stop-safe single-plant pilot (default: Pacific bleeding heart)"
    )
    pil_sub = pil.add_subparsers(dest="pilot_command", required=True)

    def pilot_common(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--plant", default=pilot.PILOT_PLANT_ID)

    def pilot_model(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--workflow", type=Path)
        parser.add_argument("--model-manifest", type=Path)

    pre = pil_sub.add_parser(
        "preflight",
        help="Check identity, evidence and model clearance; exits non-zero when stopped",
    )
    pilot_common(pre)
    pilot_model(pre)
    pre.add_argument("--skip-model", action="store_true", help="Check evidence only")
    pre.set_defaults(handler=_pilot_preflight)
    dr = pil_sub.add_parser(
        "draft",
        help="Write an UNVERIFIED GBIF taxonomy draft; optionally queue Commons photos for review",
    )
    pilot_common(dr)
    dr.add_argument("--queue-commons", action="store_true")
    dr.add_argument("--limit", type=int, default=10)
    dr.set_defaults(handler=_pilot_draft)
    pp = pil_sub.add_parser(
        "prompt", help="Build the morphology-locked prompts for both pilot styles"
    )
    pilot_common(pp)
    pp.set_defaults(handler=_pilot_prompt)
    run = pil_sub.add_parser(
        "run", help="Preflight, then generate both pilot styles through ComfyUI (candidates only)"
    )
    pilot_common(run)
    pilot_model(run)
    run.add_argument(
        "--comfyui-server", default=os.environ.get("COMFYUI_SERVER", "http://127.0.0.1:8188")
    )
    run.add_argument("--models-dir", type=Path)
    run.add_argument("--size")
    run.add_argument("--count", type=int, default=1)
    run.set_defaults(handler=_pilot_run)
    rv = pil_sub.add_parser(
        "review-package", help="Write the per-feature human review checklist for pilot candidates"
    )
    pilot_common(rv)
    rv.set_defaults(handler=_pilot_review)

    gpu = commands.add_parser(
        "gpu", help="Free-GPU job contract (Kaggle/Colab): prepare, validate and ingest; CPU only"
    )
    gpu_sub = gpu.add_subparsers(dest="gpu_command", required=True)
    gp = gpu_sub.add_parser(
        "prepare",
        help="Build a hashed job request; stops with reasons unless evidence and model licence are cleared",
    )
    gp.add_argument("--plant", required=True)
    gp.add_argument("--style", default="edwardian-watercolour")
    gp.add_argument("--count", type=int, default=1)
    gp.add_argument("--size", default="832x1216")
    gp.add_argument("--steps", type=int, default=40)
    gp.add_argument("--model-manifest", type=Path, default=None)
    gp.add_argument("--check", action="store_true", help="Check eligibility only; write nothing")
    gp.set_defaults(handler=_gpu_prepare)
    for name, handler, text in (
        ("validate-result", _gpu_validate, "Validate a returned result folder without storing it"),
        ("ingest", _gpu_ingest, "Validate and store returned images as pending-review candidates"),
    ):
        sp = gpu_sub.add_parser(name, help=text)
        sp.add_argument(
            "results", type=Path, help="Folder plant_illustrations/gpu_results/<job_id>"
        )
        sp.add_argument("--model-manifest", type=Path, default=None)
        sp.set_defaults(handler=handler)
    gpu_sub.add_parser(
        "status", help="List prepared jobs and whether results returned"
    ).set_defaults(handler=_gpu_status)
    gpu_sub.add_parser("notebooks", help="Regenerate the Kaggle and Colab notebooks").set_defaults(
        handler=_gpu_notebooks
    )

    refs = commands.add_parser(
        "references", help="Historical reference library and reference-photo acquisition"
    )
    refs_sub = refs.add_subparsers(dest="references_command", required=True)
    refs_sub.add_parser(
        "validate", help="Validate the historical reference library rights records"
    ).set_defaults(handler=_references_validate)
    acquire = refs_sub.add_parser(
        "acquire", help="Search Wikimedia Commons; optionally queue downloads for human review"
    )
    acquire.add_argument("query")
    acquire.add_argument(
        "--plant", help="Display name to queue downloads under (omit to only list)"
    )
    acquire.add_argument("--view", default="unclassified")
    acquire.add_argument("--limit", type=int, default=10)
    acquire.set_defaults(handler=_references_acquire)
    hist = refs_sub.add_parser(
        "acquire-historical",
        help="Queue British Library public-domain engravings as unverified style candidates",
    )
    hist.add_argument("query")
    hist.add_argument("--year-from", type=int, default=1850)
    hist.add_argument("--year-to", type=int, default=1910)
    hist.add_argument("--limit", type=int, default=8)
    hist.add_argument("--purpose", default="engraving-technique")
    hist.set_defaults(handler=_historical_acquire)
    promote = refs_sub.add_parser(
        "promote-historical", help="Move a reviewed candidate into the verified library"
    )
    promote.add_argument("id")
    promote.add_argument(
        "--verified-by", required=True, help="Person who checked rights and subject"
    )
    promote.set_defaults(handler=_historical_promote)
    hr = refs_sub.add_parser(
        "historical-review",
        help="Build the 70-image recovered-branch visual review package (nothing is approved)",
    )
    hr.add_argument("--check", action="store_true", help="Validate only; write nothing")
    hr.set_defaults(handler=_historical_review)
    refs_sub.add_parser(
        "catalogue", help="Build the searchable reference catalogue (HTML, JSON, CSV)"
    ).set_defaults(handler=_catalogue_build)
    find = refs_sub.add_parser("search", help="Search the reference catalogue")
    find.add_argument("text", nargs="?", default="")
    find.add_argument("--category", choices=reference_catalogue.CATEGORIES)
    find.add_argument("--purpose")
    find.add_argument("--licence")
    find.add_argument("--verified", choices=("yes", "no"))
    find.add_argument("--min-width", type=int, default=0)
    find.add_argument("--min-height", type=int, default=0)
    find.add_argument("--period", help="Date prefix, e.g. 188")
    find.set_defaults(handler=_catalogue_search)
    export = refs_sub.add_parser(
        "export", help="ZIP selected references with a provenance manifest"
    )
    export.add_argument("ids", nargs="+")
    export.add_argument("--out", type=Path, required=True)
    export.add_argument("--include-unverified", action="store_true")
    export.set_defaults(handler=_catalogue_export)
    verify = refs_sub.add_parser(
        "verify-historical", help="Guard for transferred candidate artifacts"
    )
    verify.add_argument("directory", type=Path)
    verify.set_defaults(handler=_historical_verify)
