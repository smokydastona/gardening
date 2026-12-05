#!/usr/bin/env python3
"""Inspect one explicit GBIF backbone record; never authorizes a dossier."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.assessment import assess_gbif_taxon  # noqa: E402
from gardening.research.client import ResearchClient  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("taxon_key", type=int)
    parser.add_argument("expected_name")
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "build/research/http-cache")
    args = parser.parse_args()
    result = assess_gbif_taxon(ResearchClient(args.cache_dir), args.taxon_key, args.expected_name)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if result["record_supports_exact_accepted_name"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
