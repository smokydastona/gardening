"""Deterministic plate annotation. Text is drawn here, never by the image model.

The unannotated master is left untouched; a new annotated PNG is written. Callout anchors
are fractions of the master image supplied by a human or a reviewed annotation spec, so
leader lines point where the reviewer said the structure is.
"""

from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parents[3] / "fonts"
INK = (52, 40, 30)
MARGIN_RATIO = 0.22


class AnnotationError(ValueError):
    pass


def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), size)


def _wrap(draw: ImageDraw.ImageDraw, text: str, font, width: int) -> list[str]:
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return [*lines, line] if line else lines


def validate_spec(spec: dict) -> None:
    for field in ("scientific_name", "common_name"):
        if not isinstance(spec.get(field), str) or not spec[field].strip():
            raise AnnotationError(f"{field} is required")
    seen = set()
    for callout in spec.get("callouts", []):
        label = callout.get("label")
        x, y = callout.get("anchor", (None, None))
        if not isinstance(label, str) or not label.strip():
            raise AnnotationError("each callout needs a label")
        if not (
            isinstance(x, (int, float))
            and isinstance(y, (int, float))
            and 0 <= x <= 1
            and 0 <= y <= 1
        ):
            raise AnnotationError(f"callout {label!r} anchor must be fractions in [0, 1]")
        if label in seen:
            raise AnnotationError(f"duplicate callout label {label!r}")
        seen.add(label)
        if callout.get("side") not in (None, "left", "right"):
            raise AnnotationError("callout side must be left or right")


def annotate(master: Path, spec: dict, output: Path) -> Path:
    validate_spec(spec)
    with Image.open(master) as source:
        art = source.convert("RGB")
    w, h = art.size
    side = round(w * MARGIN_RATIO)
    head = round(h * 0.09)
    foot = round(h * 0.06)
    canvas = Image.new("RGB", (w + 2 * side, h + head + foot), art.getpixel((2, 2)))
    canvas.paste(art, (side, head))
    draw = ImageDraw.Draw(canvas)
    title_font = _font("IndieFlower-Regular.ttf", max(24, h // 40))
    sci_font = _font("ArchitectsDaughter-Regular.ttf", max(18, h // 60))
    label_font = _font("ReenieBeanie.ttf", max(22, h // 50))

    title = spec["common_name"].strip()
    draw.text((canvas.width / 2, head * 0.35), title, font=title_font, fill=INK, anchor="mm")
    sub = spec["scientific_name"].strip() + (
        f"  ·  {spec['family'].strip()}" if spec.get("family") else ""
    )
    draw.text((canvas.width / 2, head * 0.75), sub, font=sci_font, fill=INK, anchor="mm")

    columns: dict[str, list[dict]] = {"left": [], "right": []}
    for callout in spec.get("callouts", []):
        side_name = callout.get("side") or ("left" if callout["anchor"][0] < 0.5 else "right")
        columns[side_name].append(callout)
    text_width = side - 40
    for name, items in columns.items():
        items.sort(key=lambda c: c["anchor"][1])
        cursor = head + 10
        for callout in items:
            lines = _wrap(draw, callout["label"], label_font, text_width)
            line_h = label_font.size + 4
            top = max(cursor, head + callout["anchor"][1] * h - line_h * len(lines) / 2)
            if top + line_h * len(lines) > head + h:
                raise AnnotationError(
                    f"no room for callout {callout['label']!r}; shorten or remove callouts"
                )
            for number, line in enumerate(lines):
                x = 20 if name == "left" else canvas.width - side + 20
                if draw.textlength(line, font=label_font) > text_width:
                    raise AnnotationError(f"callout line {line!r} is wider than the margin")
                draw.text((x, top + number * line_h), line, font=label_font, fill=INK)
            cursor = top + line_h * len(lines) + 8
            edge = (side - 8) if name == "left" else (canvas.width - side + 8)
            anchor = (side + callout["anchor"][0] * w, head + callout["anchor"][1] * h)
            draw.line(
                [(edge, top + line_h * len(lines) / 2), anchor], fill=INK, width=max(2, w // 700)
            )
            draw.ellipse([anchor[0] - 4, anchor[1] - 4, anchor[0] + 4, anchor[1] + 4], fill=INK)

    scale = spec.get("scale_bar")
    if scale:
        if (
            not scale.get("evidence_source")
            or not scale.get("fraction_of_width")
            or not scale.get("label")
        ):
            raise AnnotationError("scale_bar requires evidence_source, fraction_of_width and label")
        length = scale["fraction_of_width"] * w
        y = head + h + foot * 0.5
        draw.line([(side, y), (side + length, y)], fill=INK, width=3)
        draw.text((side + length + 12, y), scale["label"], font=sci_font, fill=INK, anchor="lm")
    if spec.get("figure_number"):
        draw.text(
            (canvas.width - 20, canvas.height - foot * 0.5),
            str(spec["figure_number"]),
            font=sci_font,
            fill=INK,
            anchor="rm",
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(output, format="PNG")
    return output


def annotate_file(master: Path, spec_path: Path, output: Path) -> Path:
    return annotate(master, json.loads(spec_path.read_text(encoding="utf-8")), output)
