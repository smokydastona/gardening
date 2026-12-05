#!/usr/bin/env python3
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign import run_campaign  # noqa: E402, I001

def main() -> int:
    parser = argparse.ArgumentParser(description="Research one stable plant ID as unverified candidates.")
    parser.add_argument("plant_id")
    parser.add_argument("--repo", type=Path, default=ROOT)
    args = parser.parse_args()
    result = run_campaign(args.repo, mode="single", plant_id=args.plant_id, batch_size=10)
    print(f"run_id={result['run_id']} processed={result['processed']} "
          f"failed_requests={len(result['failed_requests'])}")
    return int(bool(result["failed_requests"]))


if __name__ == "__main__":
    raise SystemExit(main())
