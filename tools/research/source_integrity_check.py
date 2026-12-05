#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign_report import export_reports, source_integrity  # noqa: E402

export_reports(ROOT)
rows = source_integrity(ROOT)
issues = sum(bool(row["problems"]) for row in rows)
print(f"source_records={len(rows)} records_with_issues={issues}; candidates are not production evidence")
raise SystemExit(int(issues > 0))
