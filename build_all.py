"""Single reproducible build command for the Errington publication system."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR / "src"))

from gardening.reporting.repository_inventory import record_successful_build


def run(command: list[str]) -> None:
    subprocess.run([sys.executable, *command], cwd=BASE_DIR, check=True)


def main() -> None:
    run(["validate_pipeline.py"])
    run(["produce_publication_assets.py"])
    run(["parse_errington_calendar.py"])
    run(["enrich_plant_registry.py"])
    run(["build_project_reports.py"])
    run(["build_encyclopedia_outputs.py"])
    run(["build_final_encyclopedia_pdf.py"])
    run(["build_publications.py"])
    run(["-m", "gardening.cli", "audit-visual-qa"])
    run(["build_project_reports.py"])
    run(["validate_pipeline.py", "--publication"])
    run(
        [
            "-m",
            "gardening.cli",
            "verify",
            "audit",
            "--output",
            "reports/VERIFICATION_AUDIT.json",
        ]
    )
    run(["generate_release_status.py"])
    status = record_successful_build(BASE_DIR)
    print(
        "Recorded successful build for "
        f"{status['source_commit']} at {status['completed_at_utc']}."
    )


if __name__ == "__main__":
    main()
