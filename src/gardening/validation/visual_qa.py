"""Hash-bound inventory and review gate for current publication and review PDFs."""

from __future__ import annotations

import hashlib
import json
import math
import subprocess
from datetime import date
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, UnidentifiedImageError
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
        "publications/review/Errington_Educational_Figure_Review.pdf",
        "internal review artifact",
    ),
    (
        "Errington BC Zone 8a Planting Calendar (historical source)",
        "Errington BC Zone 8a Planting Calendar.pdf",
        "historical source document; not a current recommendation",
    ),
    (
        "Errington Image Review Checklist",
        "publications/review/Errington_Image_Review_Checklist.pdf",
        "internal review artifact",
    ),
    (
        "Vegetable Gardening Encyclopedia (legacy/alternate edition)",
        "publications/historical/Vegetable_Gardening_Encyclopedia_With_Sp.pdf",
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
        "rotation_degrees": int(page.rotation) % 360,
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


def _preview_validation(root: Path, page: dict) -> tuple[bool, str]:
    preview = str(page.get("preview") or "").strip()
    preview_path = (root / preview).resolve() if preview else None
    if preview_path is None or not preview_path.is_relative_to(root.resolve()):
        return False, "preview path is missing or outside the repository"
    if not preview_path.is_file():
        return False, "rendered preview file is missing"
    dpi = page.get("render_scale_dpi")
    if not isinstance(dpi, (int, float)) or dpi < 300:
        return False, "render scale is below 300 DPI or unrecorded"
    try:
        digest = _sha256(preview_path)
        if digest != page.get("preview_sha256"):
            return False, "rendered preview hash is missing or mismatched"
        with Image.open(preview_path) as image:
            width, height = image.size
            image.verify()
    except (OSError, UnidentifiedImageError) as error:
        return False, f"rendered preview is unreadable: {error}"
    if page.get("preview_width_px") != width or page.get("preview_height_px") != height:
        return False, "rendered preview dimensions are missing or mismatched"
    media_box = page.get("media_box", {})
    width_points = float(media_box.get("width_points", 0))
    height_points = float(media_box.get("height_points", 0))
    if int(media_box.get("rotation_degrees", 0)) % 180:
        width_points, height_points = height_points, width_points
    required_width = math.floor(width_points * dpi / 72)
    required_height = math.floor(height_points * dpi / 72)
    if width < required_width or height < required_height:
        return False, "rendered preview is too small for its recorded print resolution"
    return True, ""


def _review_attribution_valid(page: dict) -> bool:
    reviewer = str(page.get("reviewer") or "").strip()
    review_date = str(page.get("review_date") or "").strip()
    if not reviewer or not review_date:
        return False
    try:
        return date.fromisoformat(review_date).isoformat() == review_date
    except ValueError:
        return False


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
    previous = (
        json.loads(previous_path.read_text(encoding="utf-8")) if previous_path.is_file() else {}
    )
    previous_publications = previous.get("publications", {})
    superseded = list(previous.get("superseded_snapshots", []))
    invalidated_render_evidence = list(previous.get("invalidated_render_evidence", []))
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
                "preview_sha256": None,
                "preview_width_px": None,
                "preview_height_px": None,
                "inspection": "NOT_INSPECTED",
                "issues": "Full print-size visual inspection pending.",
                "resolution": "OPEN",
                "final_qa": "NOT_VERIFIED",
                "reviewer": "",
                "review_date": "",
            }
            for number, page in enumerate(reader.pages, 1)
        ]
        old = previous_publications.get(filename)
        if old is None and "/" in filename:
            old = previous_publications.get(Path(filename).name)
        old = old or {}
        old_pages = old.get("pages", [])
        same_snapshot = (
            old.get("sha256") == digest
            and old.get("page_count") == len(pages)
            and [page.get("page") for page in old_pages] == list(range(1, len(pages) + 1))
        )
        if same_snapshot:
            preserved_fields = (
                "inspection",
                "issues",
                "resolution",
                "final_qa",
                "reviewer",
                "review_date",
            )
            for page, prior_page in zip(pages, old_pages):
                valid_preview, reason = _preview_validation(root, prior_page)
                if valid_preview:
                    for field in (
                        "rendered",
                        "render_scale_dpi",
                        "preview",
                        "preview_sha256",
                        "preview_width_px",
                        "preview_height_px",
                    ):
                        if field in prior_page:
                            page[field] = prior_page[field]
                    for field in preserved_fields:
                        if field in prior_page:
                            page[field] = prior_page[field]
                else:
                    if prior_page.get("rendered") or prior_page.get("preview"):
                        snapshot = {
                            "filename": filename,
                            "pdf_sha256": digest,
                            "page": prior_page.get("page"),
                            "preview": prior_page.get("preview"),
                            "reason": reason,
                        }
                        if snapshot not in invalidated_render_evidence:
                            invalidated_render_evidence.append(snapshot)
                    if _has_review_evidence([prior_page]):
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
            creation_date_value = creation_date.isoformat() if creation_date else "NOT_RECORDED"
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
        "invalidated_render_evidence": invalidated_render_evidence,
        "publications": publications,
    }


def validate_report(root: Path) -> dict:
    path = root / OUT_PATH
    errors = []
    if not path.is_file():
        return {
            "errors": [f"Missing visual QA inventory: {OUT_PATH}"],
            "summary": {
                "publications": 0,
                "pages": 0,
                "pages_inspected": 0,
                "ready": False,
            },
            "publications": {},
        }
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
    rendered_count = 0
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
        if len(pages) != actual_pages or [page.get("page") for page in pages] != list(
            range(1, actual_pages + 1)
        ):
            errors.append(
                f"{filename}: page-level records are missing, duplicated, or out of order"
            )
        page_count += actual_pages
        for page in pages:
            preview_suitable, preview_error = _preview_validation(root, page)
            has_render_record = bool(page.get("rendered") or page.get("preview"))
            if has_render_record and (page.get("rendered") is not True or not preview_suitable):
                errors.append(
                    f"{filename} page {page.get('page')}: invalid rendered-preview evidence: "
                    f"{preview_error or 'rendered flag is not true'}"
                )
            rendered_valid = page.get("rendered") is True and preview_suitable
            rendered_count += int(rendered_valid)
            if page.get("inspection") in {"PASS", "FAIL"} and not rendered_valid:
                errors.append(
                    f"{filename} page {page.get('page')}: inspection is not bound to a valid rendered preview"
                )
            inspection_recorded = page.get("inspection") in {"PASS", "FAIL"}
            attribution_valid = _review_attribution_valid(page)
            if inspection_recorded and not str(page.get("reviewer") or "").strip():
                errors.append(
                    f"{filename} page {page.get('page')}: inspection is missing reviewer identity"
                )
            if inspection_recorded and not attribution_valid:
                errors.append(
                    f"{filename} page {page.get('page')}: inspection is missing a valid ISO review date"
                )
            approved = (
                page.get("final_qa") == "APPROVED"
                and page.get("inspection") == "PASS"
                and rendered_valid
                and str(page.get("resolution") or "").upper() in {"RESOLVED", "CLOSED", "NONE"}
                and attribution_valid
            )
            inspected += int(inspection_recorded and rendered_valid and attribution_valid)
            all_approved = all_approved and approved
    summary = {
        "publications": len(actual_names),
        "pages": page_count,
        "pages_rendered": rendered_count,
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
    from gardening.reporting.repository_inventory import write_inventory

    inventory = write_inventory(root)
    report["repository_inventory_id"] = inventory["inventory_id"]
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
    for _, filename, _ in PUBLICATIONS:
        for record in report["publications"][filename]["pages"]:
            valid, _ = _preview_validation(root, record)
            needs_render = (
                record.get("rendered") is not True
                or not valid
                or (record.get("render_scale_dpi") or 0) < dpi
            )
            reviewed = (
                record.get("inspection") in {"PASS", "FAIL"}
                or record.get("final_qa") == "APPROVED"
                or bool(record.get("reviewer") or record.get("review_date"))
            )
            if needs_render and reviewed:
                raise ValueError(
                    f"{filename} page {record['page']}: cannot replace a reviewed preview; "
                    "preserve and reconcile its review evidence first."
                )
    rendered = 0
    for _, filename, _ in PUBLICATIONS:
        publication = report["publications"][filename]
        pdf_path = root / filename
        document = pdfium.PdfDocument(str(pdf_path))
        try:
            if len(document) != publication["page_count"]:
                raise ValueError(f"{filename}: page count changed during rendering.")
            for page_number, record in enumerate(publication["pages"], 1):
                valid, _ = _preview_validation(root, record)
                if record.get("rendered") is True and valid and record["render_scale_dpi"] >= dpi:
                    continue
                page = document[page_number - 1]
                bitmap = None
                try:
                    bitmap = page.render(scale=dpi / 72)
                    image = bitmap.to_pil()
                    relative_preview = (
                        Path("build")
                        / "pdf_qa"
                        / Path(filename).stem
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
                record["preview_sha256"] = _sha256(preview_path)
                record["preview_width_px"] = image.width
                record["preview_height_px"] = image.height
                rendered += 1
        finally:
            document.close()
        report_path.write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
    from gardening.reporting.repository_inventory import write_inventory

    inventory = write_inventory(root)
    report["repository_inventory_id"] = inventory["inventory_id"]
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return {"publications": len(PUBLICATIONS), "pages_rendered": rendered, "dpi": dpi}
