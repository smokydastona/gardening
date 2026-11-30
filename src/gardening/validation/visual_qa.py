"""Hash-bound inventory and review gate for current publication and review PDFs."""
from __future__ import annotations

import hashlib
import json
from datetime import date
from pathlib import Path

from pypdf import PdfReader

from gardening.publishing.combined_pdf import (
    COMPONENT_PDFS,
    PRIMARY_DELIVERABLE_PDF,
)

OUT_PATH = Path("reports") / "PAGE_VISUAL_QA.json"
PUBLICATIONS = tuple((title, filename, "component") for title, filename in COMPONENT_PDFS) + (
    ("Complete Gardening Handbook", PRIMARY_DELIVERABLE_PDF, "primary reader edition"),
    (
        "Educational Figure Review Package",
        "Errington_Educational_Figure_Review.pdf",
        "internal review artifact",
    ),
)


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _page_size(page) -> dict[str, float]:
    box = page.mediabox
    width_points = float(box.width)
    height_points = float(box.height)
    return {
        "width_points": round(width_points, 2),
        "height_points": round(height_points, 2),
        "width_inches": round(width_points / 72, 3),
        "height_inches": round(height_points / 72, 3),
    }


def _has_review_evidence(pages: list[dict]) -> bool:
    return any(
        str(page.get("inspection") or "").upper() in {"PASS", "FAIL"}
        or str(page.get("final_qa") or "").upper() not in {"", "PENDING", "NOT_VERIFIED"}
        or page.get("reviewer")
        or page.get("review_date")
        or (
            str(page.get("issues") or "").strip().casefold().rstrip(".")
            not in {"", "full print-size review pending"}
        )
        for page in pages
    )


def build_report(root: Path) -> dict:
    previous_path = root / OUT_PATH
    previous = json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.is_file() else {}
    previous_publications = previous.get("publications", {})
    superseded = list(previous.get("superseded_snapshots", []))
    publications = {}
    for title, filename, role in PUBLICATIONS:
        path = root / filename
        if not path.is_file():
            raise FileNotFoundError(f"Required publication PDF is missing: {filename}")
        reader = PdfReader(path)
        digest = _sha256(path)
        pages = [
            {
                "page": number,
                "media_box": _page_size(page),
                "rendered": False,
                "render_scale_dpi": None,
                "preview": None,
                "inspection": "NOT_INSPECTED",
                "issues": "Full print-size visual inspection pending.",
                "resolution": "OPEN",
                "final_qa": "NOT_VERIFIED",
                "reviewer": "",
                "review_date": "",
            }
            for number, page in enumerate(reader.pages, 1)
        ]
        old = previous_publications.get(filename, {})
        old_pages = old.get("pages", [])
        same_snapshot = (
            old.get("sha256") == digest
            and old.get("page_count") == len(pages)
            and [page.get("page") for page in old_pages] == list(range(1, len(pages) + 1))
        )
        if same_snapshot:
            preserved_fields = (
                "rendered", "render_scale_dpi", "preview", "inspection", "issues",
                "resolution", "final_qa", "reviewer", "review_date",
            )
            for page, prior_page in zip(pages, old_pages):
                for field in preserved_fields:
                    if field in prior_page:
                        page[field] = prior_page[field]
        elif old.get("sha256") and _has_review_evidence(old_pages):
            old_snapshot = {
                "filename": filename,
                "sha256": old["sha256"],
                "page_count": old.get("page_count", len(old_pages)),
                "pages_with_review_evidence": [
                    page for page in old_pages if _has_review_evidence([page])
                ],
            }
            if not any(
                item.get("filename") == filename and item.get("sha256") == old["sha256"]
                for item in superseded
            ):
                superseded.append(old_snapshot)
        metadata = reader.metadata
        creation_date = getattr(metadata, "creation_date", None)
        publications[filename] = {
            "title": title,
            "role": role,
            "build_command": "python build_all.py (documented; invocation not recorded in PDF metadata)",
            "build_commit": "NOT_RECORDED",
            "generation_date": "NOT_VERIFIED",
            "pdf_metadata_creation_date": creation_date.isoformat() if creation_date else "NOT_RECORDED",
            "file_size_bytes": path.stat().st_size,
            "sha256": digest,
            "page_count": len(pages),
            "intended_paper_size": "NOT_RECORDED",
            "paper_size_basis": "Per-page MediaBox dimensions are recorded in points.",
            "pages": pages,
        }
    return {
        "status": "INCOMPLETE",
        "inventory_date": date.today().isoformat(),
        "source_commit": "Not bound to PDF build; see build_commit per file.",
        "target_print_inspection_dpi": 300,
        "note": (
            "This inventory is not visual approval. Every page remains NOT_VERIFIED until it is "
            "rendered at readable print scale and inspected by a reviewer."
        ),
        "superseded_snapshots": superseded,
        "publications": publications,
    }


def validate_report(root: Path) -> dict:
    path = root / OUT_PATH
    errors = []
    if not path.is_file():
        return {"errors": [f"Missing visual QA inventory: {OUT_PATH}"], "summary": {
            "publications": 0, "pages": 0, "pages_inspected": 0, "ready": False,
        }}
    report = json.loads(path.read_text(encoding="utf-8"))
    expected_names = {filename for _, filename, _ in PUBLICATIONS}
    actual_names = set(report.get("publications", {}))
    for filename in sorted(expected_names - actual_names):
        errors.append(f"Missing publication from visual QA inventory: {filename}")
    for filename in sorted(actual_names - expected_names):
        errors.append(f"Unexpected publication in visual QA inventory: {filename}")

    page_count = 0
    inspected = 0
    all_approved = True
    for title, filename, _ in PUBLICATIONS:
        pdf_path = root / filename
        recorded = report.get("publications", {}).get(filename)
        if recorded is None or not pdf_path.is_file():
            all_approved = False
            continue
        reader = PdfReader(pdf_path)
        actual_hash = _sha256(pdf_path)
        actual_pages = len(reader.pages)
        if recorded.get("sha256") != actual_hash:
            errors.append(f"{filename}: PDF hash differs from visual QA snapshot")
        if recorded.get("page_count") != actual_pages:
            errors.append(f"{filename}: PDF page count differs from visual QA snapshot")
        pages = recorded.get("pages", [])
        if len(pages) != actual_pages or [page.get("page") for page in pages] != list(range(1, actual_pages + 1)):
            errors.append(f"{filename}: page-level records are missing, duplicated, or out of order")
        page_count += actual_pages
        for page in pages:
            review_date = str(page.get("review_date") or "").strip()
            try:
                date_valid = (
                    bool(review_date)
                    and date.fromisoformat(review_date).isoformat() == review_date
                )
            except ValueError:
                date_valid = False
            approved = (
                page.get("final_qa") == "APPROVED"
                and page.get("inspection") == "PASS"
                and page.get("rendered") is True
                and isinstance(page.get("render_scale_dpi"), (int, float))
                and page.get("render_scale_dpi") >= 300
                and bool(page.get("preview"))
                and str(page.get("resolution") or "").upper()
                in {"RESOLVED", "CLOSED", "NONE"}
                and bool(str(page.get("reviewer") or "").strip())
                and date_valid
            )
            inspected += int(page.get("inspection") in {"PASS", "FAIL"})
            all_approved = all_approved and approved
    summary = {
        "publications": len(actual_names),
        "pages": page_count,
        "pages_inspected": inspected,
        "ready": not errors and all_approved and page_count > 0,
    }
    return {"errors": errors, "summary": summary}


def write_report(root: Path) -> dict:
    report = build_report(root)
    destination = root / OUT_PATH
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report
