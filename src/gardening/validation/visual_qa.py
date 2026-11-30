"""Hash-bound inventory and review gate for current publication and review PDFs."""
from __future__ import annotations

import hashlib
import json
import math
import subprocess
from datetime import date
from pathlib import Path

from PIL import Image, UnidentifiedImageError
import pypdfium2 as pdfium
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
    (
        "Errington BC Zone 8a Planting Calendar (historical source)",
        "Errington BC Zone 8a Planting Calendar.pdf",
        "historical source document; not a current recommendation",
    ),
    (
        "Errington Image Review Checklist",
        "Errington_Image_Review_Checklist.pdf",
        "internal review artifact",
    ),
    (
        "Vegetable Gardening Encyclopedia (legacy/alternate edition)",
        "Vegetable_Gardening_Encyclopedia_With_Sp.pdf",
        "legacy/alternate publication; current publication status unresolved",
    ),
    (
        "Historical Illustration Contact Sheet",
        "reports/historical_review/CONTACT_SHEET.pdf",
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


def _tracked_pdfs(root: Path) -> set[str]:
    if not (root / ".git").exists():
        return {filename for _, filename, _ in PUBLICATIONS}
    result = subprocess.run(
        ["git", "ls-files", "--cached", "--", "*.pdf"],
        cwd=root,
        check=True,
        capture_output=True,
        text=True,
    )
    return {line.strip() for line in result.stdout.splitlines() if line.strip()}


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
        try:
            creation_date = getattr(metadata, "creation_date", None)
            creation_date_value = (
                creation_date.isoformat() if creation_date else "NOT_RECORDED"
            )
        except (TypeError, ValueError):
            creation_date_value = "INVALID_PDF_METADATA"
        publications[filename] = {
            "title": title,
            "role": role,
            "build_command": "python build_all.py (documented; invocation not recorded in PDF metadata)",
            "build_commit": "NOT_RECORDED",
            "generation_date": "NOT_VERIFIED",
            "pdf_metadata_creation_date": creation_date_value,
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
        }, "publications": {}}
    report = json.loads(path.read_text(encoding="utf-8"))
    expected_names = {filename for _, filename, _ in PUBLICATIONS}
    tracked_names = _tracked_pdfs(root)
    for filename in sorted(tracked_names - expected_names):
        errors.append(f"Tracked PDF has no visual QA role: {filename}")
    for filename in sorted(expected_names - tracked_names):
        errors.append(f"Visual QA inventory is not a tracked PDF: {filename}")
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
        if recorded is None:
            all_approved = False
            continue
        if not pdf_path.is_file():
            errors.append(f"{filename}: publication PDF is missing")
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
            preview = str(page.get("preview") or "").strip()
            preview_path = (root / preview).resolve() if preview else None
            preview_exists = (
                preview_path is not None
                and preview_path.is_relative_to(root.resolve())
                and preview_path.is_file()
            )
            preview_suitable = False
            if page.get("final_qa") == "APPROVED":
                number = page.get("page")
                if not preview_exists:
                    errors.append(f"{filename} page {number}: rendered preview is missing or outside the repository")
                elif not isinstance(number, int) or not 1 <= number <= actual_pages:
                    errors.append(f"{filename}: invalid page number for rendered preview")
                else:
                    pdf_page = reader.pages[number - 1]
                    width, height = float(pdf_page.mediabox.width), float(pdf_page.mediabox.height)
                    if pdf_page.rotation % 180:
                        width, height = height, width
                    try:
                        with Image.open(preview_path) as image:
                            image.load()
                            preview_suitable = (
                                image.width >= math.floor(width * 300 / 72)
                                and image.height >= math.floor(height * 300 / 72)
                            )
                    except (OSError, UnidentifiedImageError) as error:
                        errors.append(f"{filename} page {number}: unreadable preview: {error}")
                    if not preview_suitable:
                        errors.append(f"{filename} page {number}: preview is too small for 300 DPI inspection")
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
                and preview_suitable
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
    return {
        "errors": errors,
        "summary": summary,
        "publications": report.get("publications", {}),
    }


def write_report(root: Path) -> dict:
    report = build_report(root)
    destination = root / OUT_PATH
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return report


def render_pages(root: Path, dpi: int = 300) -> dict:
    if dpi < 300:
        raise ValueError("Print QA renders must be at least 300 DPI.")
    write_report(root)
    report_path = root / OUT_PATH
    report = json.loads(report_path.read_text(encoding="utf-8"))
    rendered = 0
    for _, filename, _ in PUBLICATIONS:
        publication = report["publications"][filename]
        pdf_path = root / filename
        document = pdfium.PdfDocument(str(pdf_path))
        try:
            if len(document) != publication["page_count"]:
                raise ValueError(f"{filename}: page count changed during rendering.")
            for page_number, record in enumerate(publication["pages"], 1):
                page = document[page_number - 1]
                bitmap = None
                try:
                    bitmap = page.render(scale=dpi / 72)
                    image = bitmap.to_pil()
                    relative_preview = (
                        Path("build") / "pdf_qa" / Path(filename).stem
                        / f"page-{page_number:04d}.jpg"
                    )
                    preview_path = root / relative_preview
                    preview_path.parent.mkdir(parents=True, exist_ok=True)
                    image.save(preview_path, format="JPEG", quality=88, optimize=True)
                finally:
                    if bitmap is not None:
                        bitmap.close()
                    page.close()
                record["rendered"] = True
                record["render_scale_dpi"] = dpi
                record["preview"] = relative_preview.as_posix()
                rendered += 1
        finally:
            document.close()
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    return {"publications": len(PUBLICATIONS), "pages_rendered": rendered, "dpi": dpi}
