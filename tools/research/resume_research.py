#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign import run_campaign  # noqa: E402, I001

def main() -> int:
    parser = argparse.ArgumentParser(description="Resume an interrupted research run from its checkpoint.")
    parser.add_argument("run_id")
    parser.add_argument("--repo", type=Path, default=ROOT)
    parser.add_argument("--batch-index", type=int, default=0)
    parser.add_argument("--batch-size", type=int, default=10)
    parser.add_argument("--all-batches", action="store_true")
    parser.add_argument("--retry-failed", action="store_true",
                        help="Retry unresolved providers without re-fetching successful providers.")
    args = parser.parse_args()
    with (args.repo / "plant_registry.csv").open(newline="", encoding="utf-8-sig") as stream:
        plant_count = sum(1 for _ in csv.DictReader(stream))
    indexes = (range((plant_count + args.batch_size - 1) // args.batch_size)
               if args.all_batches else (args.batch_index,))
    result = {}
    for index in indexes:
        result = run_campaign(args.repo, resume_run_id=args.run_id, batch_index=index,
                              batch_size=args.batch_size, retry_failed=args.retry_failed)
    print(f"run_id={result['run_id']} processed={result['processed']} "
          f"failed_requests={len(result['failed_requests'])}")
    return int(bool(result["failed_requests"]))


if __name__ == "__main__":
    raise SystemExit(main())
