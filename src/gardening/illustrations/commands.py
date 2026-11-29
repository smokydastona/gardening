"""CLI handlers for the illustration production workflow."""

from __future__ import annotations

import argparse
import json
import logging
import os
from pathlib import Path

from gardening.illustrations import manager, providers
from gardening.illustrations.annotate import AnnotationError, annotate_file
from gardening.illustrations.evidence import load_evidence, read_registry
from gardening.illustrations.prompts import build_prompt
from gardening.illustrations.art_direction import available_styles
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
    print(f"comfyui\tworkflow\tuser-supplied workflow JSON\nSource snapshot: {providers.DOCS_SNAPSHOT} ({providers.DOCS_RETRIEVED})")
    print("Recommended defaults are documented-capability choices, not measured rankings; run the pilot to compare.")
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
        options = {"workflow": args.workflow, "server": args.comfyui_server}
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
        print(build_prompt(
            check.evidence,
            row["category"],
            row.get("subcategory", ""),
            style_id=args.style,
        )["prompt"])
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
        providers.check_request(adapter.spec, providers.GenerationRequest("x", size=size, quality=args.quality))
        rows = manager.select_plants(read_registry(args.repo), args.plant, args.category)
        if args.dry_run:
            for row in rows:
                status, notes = manager.plant_status(args.repo, row)
                print(f"{row['plant_id']}\t{status}\t{'; '.join(notes[:2])}")
            print(f"Dry run: {adapter.provider}/{model} size={size} quality={args.quality}; no provider calls made.")
            return 0
        if args.exploratory:
            tally = manager.generate_exploratory(args.repo, rows, adapter, count=args.count, size=size, quality=args.quality)
            print(f"Exploratory batch finished: {tally}. Drafts are unverified and cannot be approved.")
            return 0 if not tally["failed"] else 1
        tally = manager.generate_candidates(
            args.repo, rows, adapter, count=args.count, size=size, quality=args.quality,
            style_reference=args.style_reference, style_id=args.style, force=args.force,
        )
        print(f"Batch finished: {tally}. Every candidate is pending human review; none is approved.")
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
        print(f"Wrote {operation} candidate {output}; source remains unchanged and output is pending review.")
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
        path = manager.reject_candidate(args.repo, keyify(row["display_name"]), args.candidate, args.reviewer, args.reason)
        print(f"Rejected and preserved at {path}")
        return 0
    except (ValueError, OSError) as error:
        LOGGER.error("%s", error)
        return 2


def register(commands: argparse._SubParsersAction) -> None:
    commands.add_parser("providers", help="List image models and documented capabilities").set_defaults(handler=_providers)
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
    batch.add_argument("--force", action="store_true", help="Also generate where approved art exists (never overwrites it)")
    batch.add_argument("--dry-run", action="store_true")
    batch.add_argument("--exploratory", action="store_true", help="Evidence-free unverified drafts in plant_illustrations/exploratory (never approvable)")
    batch.set_defaults(handler=_batch)

    inspect = commands.add_parser("inspect", help="Mechanical screening of one image")
    inspect.add_argument("image", type=Path)
    inspect.add_argument("--output", type=Path, help="Optional JSON report destination")
    inspect.set_defaults(handler=_inspect)

    compare = commands.add_parser("compare", help="Create a candidate/reference contact sheet for human review")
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

    refine = commands.add_parser("refine", help="Create a separate edited candidate from a pending image")
    add_processing_arguments(refine)
    refine.add_argument("--instructions", required=True)
    refine.set_defaults(handler=lambda args: _transform(args, "refinement"))

    upscale = commands.add_parser("upscale", help="Create a separate larger candidate from a pending image")
    add_processing_arguments(upscale)
    upscale.set_defaults(handler=lambda args: _transform(args, "upscaling"))
