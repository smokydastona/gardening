#!/usr/bin/env python3
"""Find source passages for chart review without approving horticultural claims."""

import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path


ROOT = Path(__file__).resolve().parent
CHARTS = (
    ("crops", "Planting Calander-Crops.png", "crop_calendar_summary.json"),
    ("ornamentals", "Planting Calander-Ornamentals.png", "ornamental_calendar_summary.json"),
)


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.casefold())


class VisibleText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.hidden = 0
        self.parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self.hidden += 1
        elif tag in {"p", "li", "tr", "td", "th", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self.hidden:
            self.hidden -= 1
        elif tag in {"p", "li", "tr", "td", "th", "h1", "h2", "h3", "h4"}:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def load_sources(directory: Path) -> tuple[list[dict], list[dict]]:
    manifest = json.loads((directory / "manifest.json").read_text(encoding="utf-8"))
    sources, failures = [], []
    for record in manifest["results"]:
        if record["status"] != "captured":
            failures.append({"source_id": record["source_id"], "error": record.get("error", "")})
            continue
        name = record["snapshot"]
        if Path(name).name != name or record["content_type"] != "text/html":
            raise ValueError(f"Invalid HTML snapshot for {record['source_id']}")
        path = directory / name
        if digest(path) != record["sha256"]:
            raise ValueError(f"Snapshot hash mismatch: {record['source_id']}")
        parser = VisibleText()
        parser.feed(path.read_text(encoding="utf-8", errors="replace"))
        lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
        sources.append({**record, "lines": [line for line in lines if line]})
    return sources, failures


def excerpt(line: str, pattern: re.Pattern[str], limit: int = 500) -> str:
    match = pattern.search(line)
    if match is None:
        raise ValueError("Excerpt line does not contain the search term")
    start = max(0, min(match.start() - (limit - len(match.group())) // 2, len(line) - limit))
    return line[start : start + limit]


def build_report(root: Path, snapshots: Path) -> dict:
    sources, failures = load_sources(snapshots)
    if not sources:
        raise ValueError("No source snapshots were captured")
    with (root / "plant_registry.csv").open(encoding="utf-8-sig", newline="") as stream:
        names: dict[str, list[str]] = {}
        for row in csv.DictReader(stream):
            names.setdefault(normalize(row["display_name"]), []).append(row["display_name"])

    charts = []
    for chart_id, image_name, summary_name in CHARTS:
        summary_path = root / summary_name
        summary = json.loads(summary_path.read_text(encoding="utf-8"))
        counts = Counter(row["normalized"] for row in summary["rows"])
        rows = []
        for row in summary["rows"]:
            candidates = names.get(normalize(row["text"]), [])
            matches = []
            if len(candidates) == 1:
                pattern = re.compile(r"(?<!\w)" + re.escape(candidates[0]) + r"(?!\w)", re.I)
                for source in sources:
                    hits = [line for line in source["lines"] if pattern.search(line)]
                    if hits:
                        matches.append({
                            "source_id": source["source_id"],
                            "url": source["final_url"],
                            "accessed_at_utc": source["accessed_at_utc"],
                            "sha256": source["sha256"],
                            "matching_lines": [excerpt(line, pattern) for line in hits[:3]],
                        })
            flags = ["ocr_and_chart_cells_require_review", "timing_not_verified"]
            if len(candidates) != 1:
                flags.append("registry_name_unresolved")
            if counts[row["normalized"]] > 1:
                flags.append("duplicate_ocr_name")
            if not matches:
                flags.append("no_exact_source_mention")
            rows.append({
                "ocr_text": row["text"],
                "image_bounds": [row["x1"], row["y1"], row["x2"], row["y2"]],
                "registry_candidates": candidates,
                "source_mentions": matches,
                "flags": flags,
                "verification_status": "REQUIRES_HUMAN_REVIEW",
            })
        charts.append({
            "chart": chart_id,
            "image": image_name,
            "image_sha256": digest(root / image_name),
            "ocr_summary": summary_name,
            "ocr_summary_sha256": digest(summary_path),
            "ocr_month_headers": summary["months"],
            "rows": rows,
        })
    return {
        "note": (
            "Exact source mentions are discovery leads, not citations or verified planting "
            "times. OCR summaries are not hash-bound to the chart images; review the images, "
            "source context, local applicability, and all timing cells independently."
        ),
        "registry_sha256": digest(root / "plant_registry.csv"),
        "source_failures": failures,
        "charts": charts,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshots", type=Path, default=Path("build/research-snapshots"))
    parser.add_argument("--output", type=Path, default=Path("build/chart-source-review.json"))
    args = parser.parse_args()
    report = build_report(ROOT, args.snapshots)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Wrote {args.output}; all chart rows require human review.")


if __name__ == "__main__":
    main()
