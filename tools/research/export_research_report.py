#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign_report import export_reports  # noqa: E402

report = export_reports(ROOT)
print(f"plants={report['plant_count']} research_records={report['processed_research_records']} "
      f"candidate_sources={report['candidate_sources']} accepted_sources={report['accepted_sources']} "
      f"eligible={report['evidence_eligible']}")
