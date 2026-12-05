"""Automated screening of candidate images and a transparent scoring rubric.

Screening finds mechanical problems only. It cannot identify a species, verify anatomy or
detect lettering, and nothing here can approve an image.
"""

from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageChops, ImageFilter, ImageStat

PRINT_TARGET = (1536, 2304)
PAPER_RGB = (240, 230, 210)

WEIGHTS = {
    "botanical_identity": 0.25,
    "morphological_accuracy": 0.25,
    "reference_fidelity": 0.15,
    "composition": 0.10,
    "illustration_quality": 0.10,
    "style_consistency": 0.05,
    "print_quality": 0.05,
    "educational_usefulness": 0.05,
}
CRITICAL_FLAGS = (
    "wrong_species",
    "incorrect_diagnostic_feature",
    "fabricated_structure",
    "unwanted_text",
)


def dhash(image: Image.Image, size: int = 8) -> int:
    small = image.convert("L").resize((size + 1, size), Image.Resampling.LANCZOS)
    pixels = list(small.tobytes())
    bits = 0
    for row in range(size):
        for col in range(size):
            bits = (bits << 1) | (
                pixels[row * (size + 1) + col] > pixels[row * (size + 1) + col + 1]
            )
    return bits


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


WATERMARK_TERMS = (
    "shutterstock",
    "getty",
    "istock",
    "adobe stock",
    "alamy",
    "dreamstime",
    "watermark",
    "sample",
    "©",
    "copyright",
)
MIN_OCR_CONFIDENCE = 0.5


def blockiness(gray: Image.Image) -> float:
    """Ratio of luminance steps on 8-pixel block boundaries to other steps (JPEG-style artefact cue)."""
    width, height = gray.size
    if width < 32 or height < 32:
        return 1.0
    pixels = gray.tobytes()
    on = off = 0
    cols_on = cols_off = 0
    for y in range(0, height, max(1, height // 64)):
        row = pixels[y * width : (y + 1) * width]
        for x in range(1, width):
            step = abs(row[x] - row[x - 1])
            if x % 8 == 0:
                on += step
                cols_on += 1
            else:
                off += step
                cols_off += 1
    if not cols_on or not cols_off or off == 0:
        return 1.0
    return (on / cols_on) / (off / cols_off)


def noise_level(gray: Image.Image) -> float:
    """Mean absolute high-frequency residual in the flattest tenth of the image."""
    small = gray.resize((max(1, gray.width // 4), max(1, gray.height // 4)), Image.Resampling.BOX)
    residual = ImageChops.difference(small, small.filter(ImageFilter.GaussianBlur(2)))
    values = sorted(residual.tobytes())
    flat = values[: max(1, len(values) // 10)]
    return sum(flat) / len(flat)


def detect_text(path: Path, engine=None) -> dict:
    """OCR scan for accidental lettering or watermarks.

    Heuristic only: OCR misses stylised, rotated or very small marks, and can read leaf veins as
    glyphs. Hits must be reviewed by a person; an empty result is not proof of absence.
    """
    if engine is None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError:
            return {
                "ran": False,
                "reason": "rapidocr-onnxruntime not installed",
                "hits": [],
                "watermark_hits": [],
            }
        engine = RapidOCR()
    result, _ = engine(str(path))
    hits = []
    for box, text, confidence in result or []:
        text = str(text).strip()
        if (
            text
            and float(confidence) >= MIN_OCR_CONFIDENCE
            and any(c.isalnum() or c == "©" for c in text)
        ):
            hits.append(
                {
                    "text": text,
                    "confidence": round(float(confidence), 3),
                    "box": [[round(float(v)) for v in pt] for pt in box],
                }
            )
    marks = sorted({t for h in hits for t in WATERMARK_TERMS if t in h["text"].lower()})
    return {
        "ran": True,
        "hits": hits,
        "watermark_hits": marks,
        "limitations": "OCR heuristic; absence of hits is not proof of no lettering.",
    }


def inspect_image(path: Path, others: dict[str, int] | None = None, ocr: bool = False) -> dict:
    """Return mechanical checks. ``others`` maps names to dhashes for duplicate detection."""
    with Image.open(path) as image:
        image.load()
        width, height = image.size
        has_alpha = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
        dpi = image.info.get("dpi")
        icc = bool(image.info.get("icc_profile"))
        if width < 5 or height < 5:
            raise ValueError("image dimensions must be at least 5x5 pixels")
        rgb = image.convert("RGB")
        fmt = image.format
        edges = rgb.convert("L").filter(ImageFilter.FIND_EDGES).crop((2, 2, width - 2, height - 2))
        sharpness = ImageStat.Stat(edges).var[0]
        border = max(8, min(width, height) // 40)
        strips = [
            rgb.crop((0, 0, width, border)),
            rgb.crop((0, height - border, width, height)),
            rgb.crop((0, 0, border, height)),
            rgb.crop((width - border, 0, width, height)),
        ]
        ink = sum(1 for s in strips if ImageStat.Stat(s.convert("L")).mean[0] < 170)
        mean = ImageStat.Stat(rgb).mean
        paper_delta = max(abs(m - p) for m, p in zip(mean, PAPER_RGB))
        digest = dhash(rgb)
        gray = rgb.convert("L")
        block = blockiness(gray)
        noise = noise_level(gray)
    text = detect_text(path) if ocr else None
    duplicates = sorted(n for n, h in (others or {}).items() if hamming(digest, h) <= 4)
    checks = {
        "format_png": fmt == "PNG",
        "portrait_2_3": abs(width / height - 2 / 3) < 0.01,
        "meets_print_target": width >= PRINT_TARGET[0] and height >= PRINT_TARGET[1],
        "sharpness_ok": sharpness > 40,
        "margins_clear": ink == 0,
        "paper_tone_near_style": paper_delta < 45,
        "near_duplicates": duplicates,
        "no_alpha_channel": not has_alpha,
        "dpi_300": bool(dpi) and min(float(dpi[0]), float(dpi[1])) >= 299.5,
        "no_jpeg_blockiness": block < 1.25,
        "noise_ok": noise < 6.0,
    }
    if text is not None:
        checks["no_text_detected"] = not text["hits"]
        checks["no_watermark_terms"] = not text["watermark_hits"]
    return {
        "native_dimensions": [width, height],
        "sharpness_edge_variance": round(sharpness, 1),
        "mean_rgb": [round(m, 1) for m in mean],
        "dhash": f"{digest:016x}",
        "dpi_metadata": [float(dpi[0]), float(dpi[1])] if dpi else None,
        "icc_profile_embedded": icc,
        "blockiness_ratio": round(block, 3),
        "flat_region_noise": round(noise, 2),
        "text_scan": text,
        "checks": checks,
        "not_assessed": ["species identity", "anatomical correctness", "reference fidelity"]
        + ([] if text is not None else ["unwanted lettering (OCR not run)"]),
        "note": "Mechanical screening only; not botanical review or approval.",
    }


def score_candidate(scores: dict[str, float], flags: dict[str, bool] | None = None) -> dict:
    """Weighted 0-5 score; any critical flag rejects regardless of the number."""
    missing = [k for k in WEIGHTS if k not in scores]
    if missing:
        raise ValueError(f"missing rubric scores: {', '.join(missing)}")
    if any(
        isinstance(scores[k], bool)
        or not isinstance(scores[k], (int, float))
        or not math.isfinite(scores[k])
        or not 0 <= scores[k] <= 5
        for k in WEIGHTS
    ):
        raise ValueError("rubric scores must be between 0 and 5")
    raised = sorted(k for k in CRITICAL_FLAGS if (flags or {}).get(k))
    total = round(sum(scores[k] * w for k, w in WEIGHTS.items()), 2)
    return {
        "weighted_score": total,
        "scores": {k: scores[k] for k in WEIGHTS},
        "critical_flags": raised,
        "decision": "REJECT"
        if raised
        else ("PRIORITISE_FOR_REVIEW" if total >= 3.5 else "LOW_PRIORITY"),
        "note": "A prioritisation aid; human botanical review is still required.",
    }


def comparison_sheet(
    candidate: Path, references: list[Path], output: Path, height: int = 900
) -> Path:
    """Side-by-side sheet: references on the left, candidate on the right, for human review."""
    if isinstance(height, bool) or not isinstance(height, int) or height < 1:
        raise ValueError("contact-sheet height must be a positive integer")
    tiles = []
    for path in [*references, candidate]:
        with Image.open(path) as image:
            image = image.convert("RGB")
            tiles.append(image.resize((max(1, round(image.width * height / image.height)), height)))
    sheet = Image.new(
        "RGB", (sum(t.width for t in tiles) + 16 * (len(tiles) + 1), height + 32), PAPER_RGB
    )
    x = 16
    for tile in tiles:
        sheet.paste(tile, (x, 16))
        x += tile.width + 16
    output.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(output)
    return output


def mechanical_failures(report: dict) -> list[str]:
    """Names of failed mechanical checks (near_duplicates counts when non-empty)."""
    failed = []
    for name, value in report["checks"].items():
        if name == "near_duplicates":
            if value:
                failed.append(f"near_duplicates:{','.join(value)}")
        elif value is not True:
            failed.append(name)
    return failed
