#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign_report import export_reports, taxonomy_conflicts  # noqa: E402

export_reports(ROOT)
rows = taxonomy_conflicts(ROOT)
print(f"taxonomy_records_requiring_human_adjudication={len(rows)}")
