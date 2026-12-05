#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.campaign_report import export_reports, reference_image_audit  # noqa: E402

export_reports(ROOT)
rows = reference_image_audit(ROOT)
unverified = sum(row["status"] != "approved" for row in rows)
print(f"reference_images={len(rows)} unverified={unverified}; no identity or rights approval was added")
raise SystemExit(int(unverified > 0))
