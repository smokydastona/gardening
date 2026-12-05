#!/usr/bin/env python3
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from gardening.illustrations.evidence import keyify, read_registry  # noqa: E402

errors = []
for row in read_registry(ROOT):
    path = ROOT / "botanical_evidence" / f"{keyify(row['display_name'])}.json"
    try:
        dossier = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        errors.append(f"{row['plant_id']}: dossier unreadable ({type(error).__name__})")
        continue
    for candidate in dossier.get("candidate_sources", []):
        if candidate.get("review_status") == "human-reviewed-approved":
            errors.append(f"{row['plant_id']}: candidate source claims approval")
    record_path = ROOT / "research" / "candidate_records" / f"{row['plant_id']}.json"
    if record_path.is_file():
        record = json.loads(record_path.read_text(encoding="utf-8"))
        if not record.get("candidate_only") or record.get("production_sources_modified") is not False:
            errors.append(f"{row['plant_id']}: automated research record lacks candidate-only boundary")
        if record.get("human_verification") != "not_performed":
            errors.append(f"{row['plant_id']}: automated research claims human verification")
        if record.get("sources"):
            errors.append(f"{row['plant_id']}: automated research wrote into production sources")
if errors:
    print("\n".join(errors), file=sys.stderr)
    raise SystemExit(1)
print("Candidate/production separation checks passed; no automated approval was detected.")
