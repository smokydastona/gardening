"""Screen historical plate lettering for possible cross-plant labels, without approval."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from difflib import SequenceMatcher
from importlib.metadata import version
from pathlib import Path

from PIL import Image, ImageDraw

from gardening.illustrations.quality import detect_text

MANIFEST = Path("reports/historical_review/REVIEW_MANIFEST.csv")
OUTPUT = Path("reports/historical_review/HISTORICAL_LABEL_OCR.json")
SHEET = Path("reports/historical_review/HISTORICAL_LABEL_OCR.png")


def _name(value: str) -> str:
    return re.sub(r"[^a-z]", "", value.casefold())


def _similar(left: str, right: str) -> bool:
    return len(left) >= 6 and len(right) >= 6 and SequenceMatcher(None, left, right).ratio() >= 0.84


def suspected_cross_labels(hits: list[dict], subject: str, names: set[str]) -> list[dict]:
    """Compare first OCR words to filename-derived names; findings are leads, not identities."""
    own = _name(subject)
    findings = []
    for hit in hits:
        words = re.findall(r"[A-Za-z]+", hit["text"])
        if not words:
            continue
        token = _name(words[0])
        if _similar(token, own):
            continue
        candidates = sorted(name for name in names if _similar(token, _name(name)))
        if candidates:
            findings.append({**hit, "possible_other_names": candidates})
    return findings


def run(root: Path) -> dict:
    try:
        from rapidocr_onnxruntime import RapidOCR
    except ImportError as error:
        raise RuntimeError("Historical label screening requires rapidocr-onnxruntime.") from error
    with (root / MANIFEST).open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    names = {Path(row["original_path"]).stem for row in rows}
    engine = RapidOCR()
    records = []
    tiles = []
    for row in rows:
        path = root / row["original_path"]
        if not path.resolve().is_relative_to(root.resolve()):
            raise ValueError(f"Image path outside repository: {row['original_path']}")
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != row["sha256"]:
            raise ValueError(f"Image hash differs from historical manifest: {row['image_id']}")
        result = detect_text(path, engine=engine)
        if not result["ran"]:
            raise RuntimeError(f"OCR did not run for {row['image_id']}")
        flags = suspected_cross_labels(result["hits"], path.stem, names)
        records.append(
            {
                "image_id": row["image_id"],
                "path": row["original_path"],
                "sha256": digest,
                "ocr_hits": result["hits"],
                "possible_cross_labels": flags,
            }
        )
        if flags:
            with Image.open(path) as image:
                for flag in flags:
                    xs = [point[0] for point in flag["box"]]
                    ys = [point[1] for point in flag["box"]]
                    crop = image.convert("RGB").crop(
                        (
                            max(0, min(xs) - 25),
                            max(0, min(ys) - 20),
                            min(image.width, max(xs) + 25),
                            min(image.height, max(ys) + 20),
                        )
                    )
                    tiles.append((row["image_id"], path.name, flag["text"], crop))
    sheet = Image.new("RGB", (900, max(80, 120 * len(tiles))), "white")
    draw = ImageDraw.Draw(sheet)
    for index, (image_id, filename, text, crop) in enumerate(tiles):
        y = 120 * index
        draw.text((10, y + 5), f"{image_id} | {filename} | OCR: {text}", fill="black")
        crop.thumbnail((850, 90))
        sheet.paste(crop, (10, y + 25))
    if not tiles:
        draw.text(
            (10, 10),
            "No candidate cross-labels detected; this is not identity verification.",
            fill="black",
        )
    output = {
        "method": "OCR first-word fuzzy matching against historical filenames, not verified taxonomy",
        "limitation": "OCR and name matching miss errors and can produce false positives; no approval.",
        "ocr_package_version": version("rapidocr-onnxruntime"),
        "manifest_sha256": hashlib.sha256((root / MANIFEST).read_bytes()).hexdigest(),
        "records": records,
        "flagged_images": sum(bool(record["possible_cross_labels"]) for record in records),
    }
    (root / OUTPUT).write_text(
        json.dumps(output, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    sheet.save(root / SHEET)
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=Path.cwd())
    args = parser.parse_args()
    result = run(args.repo.resolve())
    print(
        f"Screened {len(result['records'])} images; {result['flagged_images']} need label review."
    )


if __name__ == "__main__":
    main()
