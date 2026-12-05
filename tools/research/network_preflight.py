#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.diagnostics import diagnose, write_diagnostics  # noqa: E402

report = diagnose(ROOT / "build" / "research" / "diagnostic-cache")
write_diagnostics(report, ROOT / "reports" / "BOTANICAL_NETWORK_DIAGNOSTICS.json",
                  ROOT / "reports" / "BOTANICAL_NETWORK_DIAGNOSTICS.md")
for row in report["endpoints"]:
    print(f"{row['publisher']}: HTTP {row['http_status'] or '—'} "
          f"{row['availability']} ({row['response_time_seconds']}s)")
