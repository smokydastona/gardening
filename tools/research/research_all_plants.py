#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign import run_campaign  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description="Run resumable candidate-only botanical research.")
    parser.add_argument("--mode", choices=("all", "single", "named_batch", "failed_only",
                                           "taxonomy_conflicts", "missing_morphology",
                                           "missing_regional"), default="all")
    parser.add_argument("--plant-id", default="")
    parser.add_argument("--batch-index", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--resume-run-id", default="")
    parser.add_argument("--retry-failed", action="store_true")
    parser.add_argument("--offline", action="store_true")
    parser.add_argument("--all-batches", action="store_true")
    parser.add_argument("--repo", type=Path, default=ROOT)
    args = parser.parse_args()
    run_id = args.resume_run_id
    result = {}
    with (args.repo / "plant_registry.csv").open(newline="", encoding="utf-8-sig") as stream:
        plant_count = sum(1 for _ in csv.DictReader(stream))
    indexes = (range((plant_count + args.batch_size - 1) // args.batch_size)
               if args.all_batches else (args.batch_index,))
    for index in indexes:
        result = run_campaign(
            args.repo, mode=args.mode, plant_id=args.plant_id, batch_index=index,
            batch_size=args.batch_size, resume_run_id=run_id, offline=args.offline,
            retry_failed=args.retry_failed,
        )
        run_id = result["run_id"]
    print(f"run_id={result['run_id']} processed={result['processed']} "
          f"completed={len(result['completed_plant_ids'])} "
          f"failed_requests={len(result['failed_requests'])}")
    return 1 if result["failed_requests"] and not args.offline else 0


if __name__ == "__main__":
    raise SystemExit(main())
