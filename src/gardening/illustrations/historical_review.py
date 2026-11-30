"""Visual review package for the recovered historical illustration candidates.

The recovered commit is the immutable source: images are read from git objects and are never
copied, modified or approved here. Suspected identity comes from the filename only and is
labelled unverified; similarity scores are not identity evidence.
"""

from __future__ import annotations

import csv
import io
import json
import re
import subprocess
from collections import defaultdict
from datetime import date
from pathlib import Path

from PIL import Image

RECOVERY_COMMIT = "c7bdbde9e5fc81c514a40decc7b9bfcdb1f00da5"
RECOVERY_BRANCH = "recovered/illustration-assets-c7bdbde"
OUT_DIR = Path("reports") / "historical_review"
DECISIONS = (
    "identity_decision",
    "provenance_decision",
    "licence_decision",
    "publication_suitability",
)
STATES = {"UNRESOLVED", "ACCEPTED", "REJECTED"}
PUBLICATION_STATES = {"UNRESOLVED", "APPROVED", "REJECTED"}
HUMAN_FIELDS = (
    *DECISIONS,
    "reviewer",
    "review_date",
    "creator",
    "source",
    "licence",
    "reviewer_notes",
)
MANIFEST_FIELDS = (
    "image_id",
    "original_path",
    "suspected_identity",
    "identity_evidence_status",
    "sha256",
    "git_blob",
    "source_commit",
    "format",
    "width",
    "height",
    "file_size_bytes",
    "exact_duplicate_group",
    "near_duplicate_candidates",
    "historical_note",
    "creator",
    "source",
    "licence",
    *DECISIONS,
    "reviewer",
    "review_date",
    "reviewer_notes",
)
UNKNOWN = "UNKNOWN"
_BOT = re.compile(r"(\bbot\b|\[bot\]|copilot|automation|github-actions)", re.I)


def _git(root: Path, *args: str) -> bytes:
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True).stdout


def _ensure_commit(root: Path) -> None:
    probe = subprocess.run(
        ["git", "cat-file", "-e", f"{RECOVERY_COMMIT}^{{commit}}"], cwd=root, capture_output=True
    )
    if probe.returncode:
        _git(root, "fetch", "origin", RECOVERY_COMMIT)


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _stem(path: str) -> str:
    return Path(path).stem


def build_records(root: Path) -> list[dict[str, str]]:
    similarity = _read_csv(root / "reports" / "ILLUSTRATION_SIMILARITY_AUDIT.csv")
    notes = {
        r["source_image"].lower(): r
        for r in _read_csv(root / "reports" / "ILLUSTRATION_BRANCH_REVIEW.csv")
    }
    similarity.sort(key=lambda r: r["source_path"].lower())
    by_sha: dict[str, list[str]] = defaultdict(list)
    ids = {r["source_path"]: f"IMG-HIST-{i:03d}" for i, r in enumerate(similarity, 1)}
    for row in similarity:
        by_sha[row["sha256"]].append(ids[row["source_path"]])
    group_ids = {
        sha: f"DUP-{n}"
        for n, sha in enumerate((s for s, m in sorted(by_sha.items()) if len(m) > 1), 1)
    }
    records = []
    for row in similarity:
        path = row["source_path"]
        near = [
            ids[p] for p in row["near_duplicate_candidates_at_threshold"].split("|") if p in ids
        ]
        note = notes.get(Path(path).name.lower(), {})
        records.append(
            {
                "image_id": ids[path],
                "original_path": path,
                "suspected_identity": f"{_stem(path)} (filename only)",
                "identity_evidence_status": "UNVERIFIED: filename is not botanical evidence",
                "sha256": row["sha256"],
                "git_blob": row["git_blob"],
                "source_commit": row["source_commit"],
                "format": "PNG",
                "width": row["width"],
                "height": row["height"],
                "file_size_bytes": "",
                "exact_duplicate_group": group_ids.get(row["sha256"], ""),
                "near_duplicate_candidates": "|".join(near),
                "historical_note": (
                    note.get("exclude_or_verify", "") + " [historical note, not approval]"
                ).strip()
                if note
                else "",
                "creator": UNKNOWN,
                "source": UNKNOWN,
                "licence": UNKNOWN,
                **{d: "UNRESOLVED" for d in DECISIONS},
                "reviewer": "",
                "review_date": "",
                "reviewer_notes": "",
            }
        )
    return records


def _merge_existing(records: list[dict[str, str]], manifest: Path) -> None:
    """Keep every human-entered value across rebuilds."""
    if not manifest.exists():
        return
    previous = {r["image_id"]: r for r in _read_csv(manifest)}
    for record in records:
        old = previous.get(record["image_id"])
        if old and old.get("sha256") == record["sha256"]:
            for field in HUMAN_FIELDS:
                if old.get(field):
                    record[field] = old[field]


def validate_manifest(records: list[dict[str, str]]) -> list[str]:
    problems = []
    for r in records:
        iid = r["image_id"]
        for field in DECISIONS:
            allowed = PUBLICATION_STATES if field == "publication_suitability" else STATES
            if r[field] not in allowed:
                problems.append(f"{iid}: invalid {field} {r[field]!r}")
        decided = any(r[d] != "UNRESOLVED" for d in DECISIONS)
        if decided:
            if not r["reviewer"] or _BOT.search(r["reviewer"]):
                problems.append(f"{iid}: a decision needs a named human reviewer")
            try:
                date.fromisoformat(r["review_date"])
            except ValueError:
                problems.append(f"{iid}: a decision needs an ISO review_date")
        if r["publication_suitability"] == "APPROVED":
            if any(r[d] != "ACCEPTED" for d in DECISIONS[:3]):
                problems.append(f"{iid}: approval needs identity, provenance and licence ACCEPTED")
            if UNKNOWN in (r["creator"], r["source"], r["licence"]):
                problems.append(f"{iid}: approval needs creator, source and licence recorded")
    return problems


def _pairs(records: list[dict[str, str]]) -> list[tuple[str, str]]:
    pairs = set()
    for r in records:
        for other in filter(None, r["near_duplicate_candidates"].split("|")):
            pairs.add(tuple(sorted((r["image_id"], other))))
    return sorted(pairs)


def _thumbnail(data: bytes, height: int) -> io.BytesIO:
    with Image.open(io.BytesIO(data)) as im:
        im = im.convert("RGB")
        im.thumbnail((height * 2, height))
        out = io.BytesIO()
        im.save(out, "JPEG", quality=85)
        out.seek(0)
        return out


def _contact_sheet(
    root: Path, records: list[dict[str, str]], blobs: dict[str, bytes], target: Path
) -> None:
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfgen import canvas

    page_w, page_h = letter
    pdf = canvas.Canvas(str(target), pagesize=(page_w, page_h), pageCompression=1)
    pdf.setTitle("Historical illustration candidates - visual review sheet")
    pdf.setAuthor("Errington Gardening Encyclopedia")
    by_id = {r["image_id"]: r for r in records}
    thumbs = {r["image_id"]: ImageReader(_thumbnail(blobs[r["git_blob"]], 360)) for r in records}

    def header(title: str) -> None:
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(30, page_h - 28, title)
        pdf.setFont("Helvetica", 7.5)
        pdf.drawString(
            30,
            page_h - 39,
            f"Source: {RECOVERY_BRANCH} @ {RECOVERY_COMMIT[:7]}. "
            "Nothing here is approved; identities are filename guesses; similarity is not identity evidence.",
        )

    def cell(r: dict[str, str], x: float, y: float, w: float, h: float, image_h: float) -> None:
        pdf.rect(x, y, w, h)
        pdf.drawImage(
            thumbs[r["image_id"]],
            x + 4,
            y + h - image_h - 4,
            width=w - 8,
            height=image_h,
            preserveAspectRatio=True,
            anchor="n",
        )
        tx = x + 6
        lines = [
            ("Helvetica-Bold", f"{r['image_id']}  {r['width']}x{r['height']} {r['format']}"),
            ("Helvetica", Path(r["original_path"]).name[:34]),
            ("Helvetica", f"sha256 {r['sha256'][:20]}..."),
            ("Helvetica-Oblique", f"Suspected: {_stem(r['original_path'])[:20]} (UNVERIFIED)"),
        ]
        if r["exact_duplicate_group"]:
            lines.append(("Helvetica-Bold", f"EXACT DUPLICATE {r['exact_duplicate_group']}"))
        if r["near_duplicate_candidates"]:
            lines.append(
                (
                    "Helvetica-Bold",
                    "Near-dup: " + r["near_duplicate_candidates"].replace("IMG-HIST-", "")[:26],
                )
            )
        lines += [
            ("Helvetica", "Identity/provenance/licence: UNRESOLVED"),
            ("Helvetica", "Publication: NOT APPROVED"),
            ("Helvetica", "Reviewer / date / notes:"),
        ]
        ty = y + h - image_h - 14
        for font, text in lines:
            pdf.setFont(font, 6.8)
            pdf.drawString(tx, ty, text)
            ty -= 8.4
        pdf.line(tx, ty - 3, x + w - 6, ty - 3)
        pdf.line(tx, ty - 11, x + w - 6, ty - 11)

    cols, rows = 3, 3
    cw, ch = (page_w - 60) / cols, (page_h - 75) / rows
    for start in range(0, len(records), 9):
        header(
            f"Contact sheet - images {start + 1}-{min(start + 9, len(records))} of {len(records)}"
        )
        for offset, r in enumerate(records[start : start + 9]):
            cell(
                r,
                30 + (offset % cols) * cw,
                page_h - 55 - (offset // cols + 1) * ch,
                cw - 6,
                ch - 6,
                140,
            )
        pdf.showPage()

    groups: dict[str, list[str]] = defaultdict(list)
    for r in records:
        if r["exact_duplicate_group"]:
            groups[r["exact_duplicate_group"]].append(r["image_id"])
    comparisons = [(f"Exact duplicate group {g}", tuple(m)) for g, m in sorted(groups.items())]
    comparisons += [("Near-duplicate pair (similarity only)", p) for p in _pairs(records)]
    for title, members in comparisons:
        header(f"{title}: {' vs '.join(members)}")
        width = (page_w - 60) / len(members)
        for i, iid in enumerate(members):
            r = by_id[iid]
            pdf.drawImage(
                ImageReader(_thumbnail(blobs[r["git_blob"]], 520)),
                30 + i * width,
                60,
                width=width - 10,
                height=page_h - 130,
                preserveAspectRatio=True,
                anchor="n",
            )
            pdf.setFont("Helvetica", 8)
            pdf.drawString(
                30 + i * width,
                45,
                f"{iid} {Path(r['original_path']).name} sha256 {r['sha256'][:16]}...",
            )
        pdf.showPage()
    pdf.save()


def build(root: Path, write: bool = True) -> dict:
    _ensure_commit(root)
    records = build_records(root)
    out = root / OUT_DIR
    _merge_existing(records, out / "REVIEW_MANIFEST.csv")
    blobs: dict[str, bytes] = {}
    for r in records:
        data = _git(root, "cat-file", "blob", r["git_blob"])
        blobs[r["git_blob"]] = data
        with Image.open(io.BytesIO(data)) as im:
            if (str(im.width), str(im.height)) != (r["width"], r["height"]):
                raise ValueError(f"{r['image_id']}: dimensions differ from the audit")
        r["file_size_bytes"] = str(len(data))
    problems = validate_manifest(records)
    summary = {
        "images": len(records),
        "unique_sha256": len({r["sha256"] for r in records}),
        "exact_duplicate_groups": len(
            {r["exact_duplicate_group"] for r in records if r["exact_duplicate_group"]}
        ),
        "near_duplicate_pairs": len(_pairs(records)),
        "problems": problems,
        "approved": sum(r["publication_suitability"] == "APPROVED" for r in records),
    }
    if write:
        (out / "records").mkdir(parents=True, exist_ok=True)
        with (out / "REVIEW_MANIFEST.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=MANIFEST_FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows({k: r[k] for k in MANIFEST_FIELDS} for r in records)
        for r in records:
            record = {k: r[k] for k in MANIFEST_FIELDS}
            record["recovery_branch"] = RECOVERY_BRANCH
            record["original_file"] = "Unchanged in the recovery branch; not copied into main."
            (out / "records" / f"{r['image_id']}.json").write_text(
                json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
        _contact_sheet(root, records, blobs, out / "CONTACT_SHEET.pdf")
    return summary
