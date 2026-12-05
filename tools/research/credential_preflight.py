#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.research.credentials import preflight, write_report  # noqa: E402

result = preflight()
write_report(ROOT, result)
for provider in result["providers"]:
    print(f"{provider['provider']}: secret {'present' if provider['secret_present'] else 'missing'}; "
          f"authentication {provider['authentication']}; no secret values emitted")
