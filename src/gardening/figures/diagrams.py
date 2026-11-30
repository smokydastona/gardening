"""Deterministic, source-tracked educational diagram candidates."""

from __future__ import annotations

import hashlib
import json
import math
from datetime import date
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from gardening.illustrations.art_direction.style_validation import load_style_configuration

FONTS = Path(__file__).resolve().parents[3] / "fonts"
SIZE = (2400, 1600)
REQUIRED = ("figure_id", "title", "caption", "alt_text", "chapter", "kind", "items")
KINDS = {
    "comparison",
    "cross_section",
    "cycle",
    "flower",
    "flowchart",
    "grid",
    "habitat",
    "measurement",
    "plant",
    "seed_tray",
    "sequence",
    "site_map",
    "field_record",
    "stem",
    "timeline",
    "trellis",
    "triangle",
}


class DiagramError(ValueError):
    pass


def reviewed_source_problem(source: dict) -> str | None:
    if source.get("review_status") != "reviewed":
        return None
    fields = ("verbatim_evidence", "page_or_section", "reviewed_by", "reviewed_on")
    if any(not isinstance(source.get(key), str) or not source[key].strip() for key in fields):
        return "reviewed sources need verbatim evidence, page or section, reviewer and review date"
    try:
        date.fromisoformat(source["reviewed_on"])
    except ValueError:
        return "source review date must be an ISO date"
    return None


def validate(spec: dict) -> None:
    for key in REQUIRED:
        if not spec.get(key):
            raise DiagramError(f"spec field {key!r} is required")
    if spec["kind"] not in KINDS:
        raise DiagramError(f"kind must be one of {', '.join(sorted(KINDS))}")
    if len(spec["items"]) < 2:
        raise DiagramError("a diagram needs at least two items")
    for item in spec["items"]:
        if not item.get("label") or not item.get("detail"):
            raise DiagramError("every item needs a label and detail")
    if not spec.get("sources"):
        raise DiagramError("every figure needs at least one source record")
    for source in spec["sources"]:
        if (
            not source.get("title")
            or not source.get("url", "").startswith("https://")
            or not source.get("claim")
            or not source.get("review_status")
        ):
            raise DiagramError("each source needs a title, https URL, claim and review status")
        problem = reviewed_source_problem(source)
        if problem:
            raise DiagramError(problem)


def _wrap(draw, text, font, width):
    lines, line = [], ""
    for word in text.split():
        trial = f"{line} {word}".strip()
        if draw.textlength(trial, font=font) <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    return [*lines, line] if line else lines


def _paragraph(draw, text, center, font, fill, width, leading=None):
    leading = leading or font.size + 8
    lines = _wrap(draw, text, font, width)
    height = len(lines) * leading
    y = center[1] - height / 2
    for line in lines:
        draw.text((center[0], y), line, font=font, fill=fill, anchor="mt")
        y += leading


def _box(draw, center, item, font, small, ink, fill, width=560):
    lines = _wrap(draw, item["label"], font, width - 48)
    detail = _wrap(draw, item["detail"], small, width - 48)
    height = max(140, 42 + len(lines) * (font.size + 6) + len(detail) * (small.size + 5))
    x0, y0 = center[0] - width / 2, center[1] - height / 2
    draw.rounded_rectangle(
        [x0, y0, x0 + width, y0 + height],
        24,
        fill=fill,
        outline=ink,
        width=4,
    )
    y = y0 + 20
    for line in lines:
        draw.text((center[0], y), line, font=font, fill=ink, anchor="mt")
        y += font.size + 6
    for line in detail:
        draw.text((center[0], y), line, font=small, fill=ink, anchor="mt")
        y += small.size + 5
    return (x0, y0, x0 + width, y0 + height)


def _arrow(draw, a, b, box_a, box_b, ink):
    def edge(box, toward):
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        dx, dy = toward[0] - cx, toward[1] - cy
        scale = min(
            (box[2] - box[0]) / 2 / abs(dx) if dx else math.inf,
            (box[3] - box[1]) / 2 / abs(dy) if dy else math.inf,
        )
        return cx + dx * scale, cy + dy * scale

    start, end = edge(box_a, b), edge(box_b, a)
    draw.line([start, end], fill=ink, width=6)
    angle = math.atan2(end[1] - start[1], end[0] - start[0])
    for side in (-0.45, 0.45):
        draw.line(
            [
                end,
                (
                    end[0] - 34 * math.cos(angle + side),
                    end[1] - 34 * math.sin(angle + side),
                ),
            ],
            fill=ink,
            width=6,
        )


def _rgb(value: str) -> tuple[int, int, int]:
    return tuple(int(value[index : index + 2], 16) for index in (1, 3, 5))


def _draw_stem_icon(draw, box, icon, ink, green, soil, accent):
    x0, y0, x1, y1 = box
    cx = (x0 + x1) / 2
    mid = (y0 + y1) / 2
    if icon in {
        "taproot",
        "fibrous",
        "dry-soil",
        "moist-soil",
        "wet-soil",
        "open-soil",
        "compact-soil",
    }:
        horizon = mid
        draw.line((x0 + 45, horizon, x1 - 45, horizon), fill=soil, width=5)
        draw.line((cx, y0 + 18, cx, horizon), fill=green, width=12)
        if icon == "taproot":
            draw.line((cx, horizon, cx, y1 - 15), fill=soil, width=9)
            for offset in (35, 75, 120):
                y = horizon + offset
                draw.line((cx, y, cx - 70, y - 28), fill=soil, width=5)
                draw.line((cx, y, cx + 65, y - 32), fill=soil, width=5)
        elif icon == "fibrous":
            for offset in (-90, -55, -20, 20, 55, 90):
                draw.line((cx, horizon, cx + offset, y1 - 18), fill=soil, width=5)
        else:
            count = 8 if icon in {"open-soil", "moist-soil"} else 3
            for i in range(count):
                x = x0 + 50 + (i + 1) * (x1 - x0 - 100) / (count + 1)
                for j in range(3 if count > 3 else 2):
                    r = 9 if count > 3 else 6
                    draw.ellipse(
                        (x - r, horizon + 24 + j * 42 - r, x + r, horizon + 24 + j * 42 + r),
                        fill=accent,
                    )
    elif icon in {"alternate", "opposite", "whorled", "parallel", "netted"}:
        draw.line((cx, y0 + 15, cx, y1 - 12), fill=green, width=10)
        for i, y in enumerate((y0 + 45, mid, y1 - 45)):
            sides = (
                (-1, 1)
                if icon in {"opposite", "netted"}
                else ((-1, 1, 0) if icon == "whorled" else ((-1,) if i % 2 == 0 else (1,)))
            )
            for side in sides:
                tipx = cx + side * 115
                tipy = y - 35 if side < 0 else y + 35
                if side == 0:
                    tipx, tipy = cx + 90, y - 75
                draw.line((cx, y, tipx, tipy), fill=green, width=5)
                draw.ellipse(
                    (min(cx, tipx), min(y, tipy), max(cx, tipx), max(y, tipy)),
                    outline=green,
                    width=5,
                )
    elif icon in {"bulb", "corm", "tuber", "rhizome"}:
        if icon in {"bulb", "corm"}:
            draw.ellipse(
                (cx - 80, mid - 75, cx + 80, mid + 80), outline=soil, width=7, fill=(230, 207, 165)
            )
            if icon == "bulb":
                for offset in (-42, 0, 42):
                    draw.arc(
                        (cx - 65 + offset / 3, mid - 60, cx + 65 - offset / 3, mid + 70),
                        70,
                        290,
                        fill=accent,
                        width=5,
                    )
            draw.line((cx, mid - 75, cx, y0 + 10), fill=green, width=8)
        elif icon == "tuber":
            draw.ellipse(
                (cx - 125, mid - 62, cx + 125, mid + 62),
                outline=soil,
                width=7,
                fill=(230, 207, 165),
            )
            for dx, dy in ((-55, -18), (30, -35), (70, 20), (-12, 35)):
                draw.ellipse((cx + dx - 7, mid + dy - 7, cx + dx + 7, mid + dy + 7), fill=green)
        else:
            draw.line((x0 + 40, mid, x1 - 40, mid), fill=soil, width=15)
            for x in (x0 + 95, cx, x1 - 95):
                draw.line((x, mid, x, mid - 60), fill=green, width=6)
                draw.ellipse((x - 18, mid - 90, x + 18, mid - 54), fill=green)
    elif icon in {"ladybeetle", "bee", "hoverfly", "lacewing"}:
        body = (cx - 100, mid - 38, cx + 100, mid + 38)
        draw.ellipse(body, outline=ink, width=5, fill=accent if icon != "bee" else (222, 169, 60))
        if icon == "ladybeetle":
            draw.line((cx, mid - 36, cx, mid + 36), fill=ink, width=4)
            for dx in (-55, 55):
                for dy in (-12, 13):
                    draw.ellipse((cx + dx - 7, mid + dy - 7, cx + dx + 7, mid + dy + 7), fill=ink)
        elif icon == "bee":
            for dx in (-38, 0, 38):
                draw.line((cx + dx, mid - 30, cx + dx, mid + 30), fill=ink, width=9)
            draw.ellipse((cx - 65, mid - 90, cx - 5, mid - 30), outline=ink, width=4)
            draw.ellipse((cx + 5, mid - 90, cx + 65, mid - 30), outline=ink, width=4)
        elif icon == "lacewing":
            draw.line((cx - 85, mid, cx + 85, mid), fill=ink, width=5)
            for side in (-1, 1):
                draw.line((cx - 12, mid, cx + side * 135, mid - 65), fill=green, width=4)
                draw.line((cx - 12, mid, cx + side * 135, mid + 65), fill=green, width=4)
        else:
            for dx in (-55, 0, 55):
                draw.line((cx + dx, mid + 25, cx + dx - 25, mid + 82), fill=ink, width=4)
            draw.line((cx + 80, mid - 10, cx + 120, mid - 55), fill=ink, width=4)
            draw.line((cx + 80, mid - 10, cx + 130, mid + 5), fill=ink, width=4)
    elif icon in {"sturdy-seedling", "leggy-seedling"}:
        ground = y0 + (y1 - y0) * 0.7
        top = y0 + 30 if icon == "leggy-seedling" else ground - 100
        draw.line((x0 + 40, ground, x1 - 40, ground), fill=soil, width=5)
        draw.line((cx, ground, cx, top), fill=green, width=9)
        leaf_y = top + 45
        for side in (-1, 1):
            tip_x = cx + side * 75
            draw.line((cx, leaf_y + 15, tip_x, leaf_y), fill=green, width=5)
            draw.ellipse(
                (tip_x - 35, leaf_y - 20, tip_x + 35, leaf_y + 20),
                fill=(197, 207, 157),
                outline=green,
                width=3,
            )
        for side in (-1, 1):
            draw.line((cx, ground, cx + side * 55, y1 - 20), fill=soil, width=4)
    elif icon in {"drip-line", "field-note", "colour", "size", "firmness", "time"}:
        if icon == "drip-line":
            draw.line((x0 + 25, mid - 28, x1 - 25, mid - 28), fill=soil, width=9)
            for x in range(int(x0 + 55), int(x1 - 25), 55):
                draw.line((x, mid - 22, x, mid + 15), fill=green, width=5)
                draw.ellipse((x - 6, mid + 15, x + 6, mid + 31), fill=(77, 134, 173))
        elif icon == "field-note":
            draw.rounded_rectangle(
                (cx - 95, mid - 95, cx + 95, mid + 95),
                radius=12,
                fill=(246, 240, 226),
                outline=ink,
                width=5,
            )
            for y in (mid - 45, mid, mid + 45):
                draw.line((cx - 60, y, cx + 60, y), fill=soil, width=4)
        elif icon == "colour":
            draw.ellipse((cx - 65, mid - 65, cx + 65, mid + 65), fill=accent, outline=ink, width=5)
        elif icon == "size":
            draw.ellipse((cx - 85, mid - 50, cx - 5, mid + 30), outline=green, width=5)
            draw.ellipse((cx + 10, mid - 80, cx + 90, mid + 60), outline=soil, width=5)
        elif icon == "time":
            draw.ellipse((cx - 75, mid - 75, cx + 75, mid + 75), outline=ink, width=5)
            draw.line((cx, mid, cx, mid - 48), fill=ink, width=5)
            draw.line((cx, mid, cx + 42, mid + 20), fill=ink, width=5)
        else:
            draw.rounded_rectangle(
                (cx - 80, mid - 70, cx + 80, mid + 70),
                radius=22,
                outline=ink,
                width=5,
            )
            draw.line((cx - 45, mid, cx + 45, mid), fill=soil, width=5)
    else:
        draw.ellipse((cx - 72, mid - 72, cx + 72, mid + 72), fill=accent, outline=ink, width=5)
        draw.line((cx - 38, mid, cx + 38, mid), fill=green, width=8)
        draw.line((cx, mid - 38, cx, mid + 38), fill=green, width=8)


def _draw_plant(draw, ink, green, soil, accent):
    cx, ground = 1200, 1030
    draw.line((170, ground, 2230, ground), fill=soil, width=6)
    draw.line((cx, 450, cx, ground), fill=green, width=16)
    draw.line((cx, ground, cx, 1430), fill=soil, width=9)
    for y, side in ((620, -1), (760, 1), (860, -1)):
        draw.line((cx, y, cx + side * 315, y - 105), fill=green, width=9)
        draw.ellipse(
            (cx + side * 335 - 95, y - 195, cx + side * 335 + 95, y - 45),
            outline=green,
            width=7,
            fill=(197, 207, 157),
        )
    for offset in (-80, -40, 0, 40, 80):
        draw.line((cx, 1220 + abs(offset), cx + offset * 2.4, 1420), fill=soil, width=5)
    for angle in range(0, 360, 60):
        a = math.radians(angle)
        x, y = cx + 72 * math.cos(a), 435 + 72 * math.sin(a)
        draw.ellipse((x - 48, y - 65, x + 48, y + 65), fill=accent, outline=ink, width=4)
    draw.ellipse((cx - 38, 397, cx + 38, 473), fill=(218, 179, 80), outline=ink, width=4)


def _draw_flower(draw, ink, green, accent):
    cx, cy = 1200, 780
    for angle in range(0, 360, 45):
        a = math.radians(angle)
        x, y = cx + 175 * math.cos(a), cy + 175 * math.sin(a)
        draw.ellipse(
            (x - 110, y - 190, x + 110, y + 190), fill=(226, 190, 166), outline=ink, width=5
        )
    draw.ellipse(
        (cx - 125, cy - 125, cx + 125, cy + 125), fill=(224, 181, 73), outline=ink, width=5
    )
    draw.line((cx, cy + 125, cx, cy + 390), fill=green, width=12)
    draw.ellipse(
        (cx - 130, cy + 260, cx - 15, cy + 315), fill=(166, 189, 133), outline=green, width=5
    )
    draw.ellipse(
        (cx + 15, cy + 300, cx + 130, cy + 355), fill=(166, 189, 133), outline=green, width=5
    )
    for dx in (-50, 0, 50):
        draw.line((cx + dx, cy + 80, cx + dx, cy + 250), fill=ink, width=4)
        draw.ellipse((cx + dx - 10, cy + 60, cx + dx + 10, cy + 80), fill=(197, 139, 77))


def _draw_sequence(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, small, green, soil, accent = colours
    items = spec["items"]
    n = len(items)
    cy = 825
    gap = SIZE[0] / n
    width = min(520, int(gap - 46))
    centers = [(gap * (i + 0.5), cy) for i in range(n)]
    boxes = []
    for i, (center, item) in enumerate(zip(centers, items)):
        top = (center[0], cy - 155)
        draw.ellipse(
            (top[0] - 62, top[1] - 62, top[0] + 62, top[1] + 62),
            fill=accent if i % 2 else green,
            outline=ink,
            width=4,
        )
        draw.text(top, str(i + 1), font=body, fill=(255, 255, 255), anchor="mm")
        boxes.append(_box(draw, (center[0], cy + 110), item, body, small, ink, fill, width))
    for i in range(n - 1):
        _arrow(draw, centers[i], centers[i + 1], boxes[i], boxes[i + 1], ink)


def _draw_cycle(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, small, green, soil, accent = colours
    items = spec["items"]
    n = len(items)
    radius_x, radius_y = (740, 410) if n < 6 else (760, 460)
    centers = [
        (
            SIZE[0] / 2 + radius_x * math.cos(2 * math.pi * i / n - math.pi / 2),
            850 + radius_y * math.sin(2 * math.pi * i / n - math.pi / 2),
        )
        for i in range(n)
    ]
    width = min(610, int(1600 / max(2, n // 2)))
    width = max(width, 420)
    boxes = [_box(draw, c, it, body, small, ink, fill, width) for c, it in zip(centers, items)]
    for i in range(n):
        _arrow(draw, centers[i], centers[(i + 1) % n], boxes[i], boxes[(i + 1) % n], ink)


def _draw_comparison(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, small, green, soil, accent = colours
    items = spec["items"]
    columns = 2
    rows = math.ceil(len(items) / columns)
    card_w, card_h = 1010, min(520, 1080 // rows)
    left, top = 170, 300
    for index, item in enumerate(items):
        col, row = index % columns, index // columns
        x0, y0 = left + col * 1060, top + row * (card_h + 28)
        box = (x0, y0, x0 + card_w, y0 + card_h)
        draw.rounded_rectangle(box, radius=30, fill=fill, outline=ink, width=4)
        draw.text((x0 + card_w / 2, y0 + 54), item["label"], font=body, fill=ink, anchor="mm")
        icon_box = (x0 + 110, y0 + 120, x0 + 420, y0 + card_h - 40)
        _draw_stem_icon(draw, icon_box, item.get("icon", ""), ink, green, soil, accent)
        _paragraph(
            draw,
            item["detail"],
            (x0 + 700, y0 + card_h / 2 + 25),
            small,
            ink,
            500,
        )


def _draw_cross_section(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    if spec["slug"] == "soil-horizons":
        x0, x1, y0, y1 = 250, 2150, 370, 1350
        colors = [
            (217, 198, 155),
            (151, 117, 77),
            (175, 145, 104),
            (205, 182, 143),
            (143, 125, 104),
        ]
        h = (y1 - y0) / len(spec["items"])
        for index, item in enumerate(spec["items"]):
            top = y0 + index * h
            bottom = top + h
            draw.rectangle((x0, top, x1, bottom), fill=colors[index], outline=ink, width=3)
            draw.text(
                (x0 + 100, (top + bottom) / 2), item["label"], font=body, fill=ink, anchor="lm"
            )
            _paragraph(
                draw, item["detail"], ((x0 + x1) / 2 + 220, (top + bottom) / 2), small, ink, 950
            )
        for x in (500, 930, 1400, 1830):
            draw.line((x, y0 - 90, x, y0 + 70), fill=green, width=5)
            draw.polygon(((x - 13, y0 + 62), (x + 13, y0 + 62), (x, y0 + 90)), fill=green)
        return

    if spec["slug"] == "frost-pocket":
        terrain = ((280, 660), (720, 780), (1100, 900), (1440, 860), (1810, 735), (2120, 650))
        draw.polygon(
            [*terrain, (2120, 1020), (280, 1020)],
            fill=(177, 143, 103),
            outline=soil,
        )
        draw.line(terrain, fill=green, width=12, joint="curve")
        for start, end in (((650, 540), (1040, 815)), ((1720, 520), (1400, 790))):
            draw.line((start, end), fill=(77, 134, 173), width=7)
            draw.polygon(
                ((end[0] - 18, end[1] - 34), (end[0] + 18, end[1] - 34), end),
                fill=(77, 134, 173),
            )
        for x, y, label in ((690, 590, "UPPER"), (1390, 770, "LOWER")):
            draw.ellipse((x - 17, y - 17, x + 17, y + 17), fill=accent, outline=ink, width=3)
            draw.text((x, y - 42), label, font=small, fill=ink, anchor="mm")
        centers = ((390, 1220), (920, 1220), (1450, 1220), (1980, 1220))
        for item, center in zip(spec["items"], centers):
            _box(draw, center, item, body, small, ink, fill, 480)
        return

    ground = 900
    draw.rectangle((280, ground, 2120, 1300), fill=(177, 143, 103), outline=soil, width=5)
    for x in range(340, 2100, 120):
        draw.ellipse((x, 980 + (x % 60), x + 12, 992 + (x % 60)), fill=(125, 98, 68))

    if spec["slug"] == "mulching":
        draw.rectangle(
            (360, ground - 65, 1000, ground), fill=(211, 183, 132), outline=soil, width=3
        )
        draw.rectangle(
            (1400, ground - 65, 2040, ground), fill=(211, 183, 132), outline=soil, width=3
        )
        draw.line((1200, 530, 1200, ground), fill=green, width=14)
        for side, y in ((-1, 620), (1, 700)):
            draw.ellipse(
                (1200 + side * 160 - 100, y - 55, 1200 + side * 160 + 100, y + 55),
                fill=(183, 202, 145),
                outline=green,
                width=5,
            )
        for dx in (-100, -50, 0, 50, 100):
            draw.line((1200, ground, 1200 + dx * 2, 1160), fill=(221, 214, 182), width=5)
        draw.line((1030, 750, 1370, 750), fill=accent, width=5)
    elif spec["slug"] == "raised-bed":
        draw.rectangle((610, 520, 1790, 960), fill=(197, 165, 119), outline=soil, width=8)
        draw.rectangle((625, 540, 1775, 895), fill=(164, 128, 88), outline=ink, width=3)
        draw.line((610, 520, 610, 960), fill=soil, width=20)
        draw.line((1790, 520, 1790, 960), fill=soil, width=20)
        draw.line((1200, 365, 1200, 730), fill=green, width=14)
        for side, y in ((-1, 490), (1, 570)):
            draw.ellipse(
                (1200 + side * 150 - 85, y - 45, 1200 + side * 150 + 85, y + 45),
                fill=(183, 202, 145),
                outline=green,
                width=4,
            )
        for dx in (-95, -45, 0, 45, 95):
            draw.line((1200, 720, 1200 + dx * 2, 910), fill=(232, 220, 187), width=5)
        draw.text((1200, 1050), "Native soil below bed", font=small, fill=ink, anchor="mm")
    elif spec["slug"] == "container":
        draw.polygon(
            ((760, 500), (1640, 500), (1510, 1180), (890, 1180)), fill=(191, 157, 111), outline=soil
        )
        draw.line((760, 500, 890, 1180, 1510, 1180, 1640, 500), fill=soil, width=12, joint="curve")
        draw.polygon(((800, 560), (1600, 560), (1500, 1120), (900, 1120)), fill=(163, 126, 87))
        draw.line((1200, 510, 1200, 780), fill=green, width=13)
        for side, y in ((-1, 590), (1, 640)):
            draw.ellipse(
                (1200 + side * 150 - 85, y - 45, 1200 + side * 150 + 85, y + 45),
                fill=(183, 202, 145),
                outline=green,
                width=4,
            )
        for dx in (-90, -45, 0, 45, 90):
            draw.line((1200, 780, 1200 + dx * 2, 1060), fill=(232, 220, 187), width=5)
        draw.ellipse((1175, 1170, 1225, 1210), fill=(246, 240, 226), outline=ink, width=3)
        draw.line((1200, 1215, 1200, 1280), fill=(77, 134, 173), width=7)
    elif spec["slug"] == "frost-protection":
        draw.line((650, ground, 1750, ground), fill=green, width=10)
        draw.line((1200, ground, 1200, 635), fill=green, width=12)
        for side, y in ((-1, 700), (1, 760)):
            draw.ellipse(
                (1200 + side * 135 - 75, y - 42, 1200 + side * 135 + 75, y + 42),
                fill=(183, 202, 145),
                outline=green,
                width=4,
            )
        points = []
        for i in range(41):
            x = 570 + i * 31
            ratio = (x - 570) / (1240)
            y = ground - 400 * math.sin(math.pi * ratio)
            points.append((x, y))
        draw.line(points, fill=accent, width=10, joint="curve")
        draw.line((570, ground - 5, 570, ground + 35), fill=soil, width=8)
        draw.line((1810, ground - 5, 1810, ground + 35), fill=soil, width=8)
        for x in (570, 1810):
            draw.ellipse((x - 25, ground + 20, x + 25, ground + 40), fill=soil)
        draw.text((1200, 360), "Cover supported above foliage", font=small, fill=ink, anchor="mm")

    centers = ((420, 400), (1980, 400), (420, 1250), (1980, 1250))
    for item, center in zip(spec["items"], centers):
        _box(draw, center, item, body, small, ink, fill, 560)


def _draw_triangle(spec, draw, fonts, colours):
    body, small = fonts[1], fonts[2]
    ink, _, green, soil, accent = colours
    top = (1200, 360)
    left, right = (470, 1300), (1930, 1300)
    draw.line((top, left, right, top), fill=ink, width=7)
    for ratio in (0.2, 0.4, 0.6, 0.8):
        y = top[1] + (left[1] - top[1]) * ratio
        x_left = top[0] + (left[0] - top[0]) * ratio
        x_right = top[0] + (right[0] - top[0]) * ratio
        draw.line((x_left, y, x_right, y), fill=(183, 166, 135), width=3)
        draw.text(
            (x_left - 28, y),
            f"{100 - int(ratio * 100)}% clay",
            font=small,
            fill=ink,
            anchor="rm",
        )
    draw.text((top[0], top[1] - 55), "CLAY", font=body, fill=ink, anchor="mm")
    draw.text((left[0] - 45, left[1] + 55), "SAND", font=body, fill=ink, anchor="mm")
    draw.text((right[0] + 45, right[1] + 55), "SILT", font=body, fill=ink, anchor="mm")
    draw.text(
        (1200, 235),
        "Clay guides only; use official NRCS boundaries to classify.",
        font=small,
        fill=ink,
        anchor="mm",
    )


def _draw_measurement(draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    y = 870
    x0, x1 = 350, 2050
    draw.line((x0, y, x1, y), fill=ink, width=8)
    for i in range(5):
        x = x0 + (x1 - x0) * i / 4
        draw.line((x, y - 35, x, y + 35), fill=ink, width=7)
        draw.ellipse((x - 26, y - 26, x + 26, y + 26), fill=green, outline=ink, width=3)
        if i < 4:
            draw.text(
                ((x + (x0 + (x1 - x0) * (i + 1) / 4)) / 2, y + 100),
                "0.3 m",
                font=small,
                fill=ink,
                anchor="mm",
            )
    draw.text((x0, y - 95), "0 m", font=small, fill=ink, anchor="mm")
    draw.text((x1, y - 95), "1.2 m", font=small, fill=ink, anchor="mm")
    _paragraph(draw, "1.2 m ÷ 0.3 m = 4 intervals", (1200, 440), body, ink, 1600)
    _paragraph(
        draw,
        "With both endpoints used: up to 5 positions. Edge clearance changes the result.",
        (1200, 1250),
        small,
        ink,
        1800,
    )


def _draw_grid(draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    x0, y0, cell = 740, 300, 230
    for row in range(4):
        for col in range(4):
            x, y = x0 + col * cell, y0 + row * cell
            draw.rectangle(
                (x, y, x + cell, y + cell),
                fill=fill if (row + col) % 2 else (226, 215, 187),
                outline=ink,
                width=4,
            )
            cx, cy = x + cell / 2, y + cell / 2
            draw.ellipse((cx - 20, cy - 20, cx + 20, cy + 20), fill=green)
    draw.rounded_rectangle(
        (x0 - 65, y0 - 70, x0 + 4 * cell + 65, y0 + 4 * cell + 70),
        radius=20,
        outline=soil,
        width=12,
    )
    draw.text(
        (1200, 1360),
        "Access paths around the bed · schematic, not to scale",
        font=small,
        fill=ink,
        anchor="mm",
    )


def _draw_site_map(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    x0, y0, x1, y1 = 520, 330, 1880, 1030
    draw.rounded_rectangle((x0, y0, x1, y1), 28, fill=(239, 232, 214), outline=soil, width=7)
    draw.rectangle(
        (x0 + 55, y0 + 65, x0 + 410, y0 + 280), fill=(210, 196, 169), outline=ink, width=5
    )
    draw.text((x0 + 230, y0 + 175), "HOUSE", font=small, fill=ink, anchor="mm")
    bed_boxes = (
        (x0 + 500, y0 + 70, x0 + 850, y0 + 260),
        (x0 + 500, y0 + 440, x0 + 850, y0 + 630),
        (x0 + 950, y0 + 70, x0 + 1280, y0 + 260),
        (x0 + 950, y0 + 440, x0 + 1280, y0 + 630),
    )
    labels = ("BED A", "BED B", "BED C", "BED D")
    for box, label in zip(bed_boxes, labels):
        draw.rounded_rectangle(box, 18, fill=(197, 207, 157), outline=green, width=5)
        draw.text(
            ((box[0] + box[2]) / 2, (box[1] + box[3]) / 2), label, font=small, fill=ink, anchor="mm"
        )
    draw.line((x0 + 450, y0 + 330, x1 - 45, y0 + 330), fill=(246, 240, 226), width=72)
    draw.line((x0 + 900, y0 + 35, x0 + 900, y1 - 35), fill=(246, 240, 226), width=72)
    if spec["slug"] == "microclimate-map":
        draw.ellipse((x0 + 85, y0 + 400, x0 + 185, y0 + 500), outline=accent, width=8)
        draw.line((x0 + 135, y0 + 380, x0 + 135, y0 + 520), fill=accent, width=5)
        draw.line((x0 + 65, y0 + 450, x0 + 205, y0 + 450), fill=accent, width=5)
        draw.text((x0 + 135, y0 + 550), "SUN", font=small, fill=ink, anchor="mm")
        draw.line((x0 + 420, y0 + 300, x0 + 700, y0 + 300), fill=(77, 134, 173), width=8)
        draw.polygon(
            ((x0 + 700, y0 + 300), (x0 + 660, y0 + 275), (x0 + 660, y0 + 325)),
            fill=(77, 134, 173),
        )
        draw.text((x1 - 90, y0 + 380), "N", font=body, fill=ink, anchor="mm")
        draw.line((x1 - 90, y0 + 410, x1 - 90, y0 + 490), fill=ink, width=6)
    elif spec["slug"] == "succession-bed-map":
        draw.line((x0 + 550, y0 + 350, x0 + 1190, y0 + 350), fill=accent, width=9)
        draw.polygon(
            ((x0 + 1190, y0 + 350), (x0 + 1148, y0 + 322), (x0 + 1148, y0 + 378)),
            fill=accent,
        )
        draw.text((x0 + 720, y0 + 390), "CURRENT", font=small, fill=ink, anchor="mm")
        draw.text((x0 + 1410, y0 + 390), "NEXT: CHECK FIRST", font=small, fill=ink, anchor="mm")
    else:
        draw.text((x0 + 1030, y0 + 380), "KEEP ROUTES OPEN", font=small, fill=ink, anchor="mm")
    for index, item in enumerate(spec["items"]):
        center = (300 + index * 600, 1285)
        _box(draw, center, item, body, small, ink, fill, 540)


def _draw_field_record(spec, draw, fonts, colours, fill):
    _, _, small = fonts
    ink, _, green, soil, _ = colours
    x0, y0, x1, y1 = 240, 300, 2160, 1320
    draw.rounded_rectangle((x0, y0, x1, y1), 28, fill=(246, 240, 226), outline=soil, width=7)
    row_height = (y1 - y0 - 80) / len(spec["items"])
    for index, item in enumerate(spec["items"]):
        top = y0 + 40 + index * row_height
        bottom = top + row_height
        if index:
            draw.line((x0 + 35, top, x1 - 35, top), fill=(183, 166, 135), width=3)
        center_y = (top + bottom) / 2
        draw.text((x0 + 65, center_y), item["label"], font=small, fill=ink, anchor="lm")
        detail_lines = _wrap(draw, item["detail"], small, x1 - x0 - 760)
        for line_index, line in enumerate(detail_lines[:2]):
            draw.text(
                (
                    x0 + 610,
                    center_y + (line_index - (len(detail_lines) - 1) / 2) * (small.size + 4),
                ),
                line,
                font=small,
                fill=soil,
                anchor="lm",
            )
        draw.line((x0 + 65, bottom - 22, x1 - 70, bottom - 22), fill=green, width=3)


def _draw_flowchart(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    items = spec["items"]
    if len(items) < 4:
        _draw_sequence(spec, draw, (title, body, small), colours, fill)
        return
    top = _box(draw, (1200, 410), items[0], body, small, ink, fill, 760)
    count = len(items) - 2
    centers = [(1200 + (i - (count - 1) / 2) * 570, 870) for i in range(count)]
    boxes = [
        _box(draw, center, items[i + 1], body, small, ink, fill, 500)
        for i, center in enumerate(centers)
    ]
    for center, box in zip(centers, boxes):
        _arrow(draw, (1200, 410), center, top, box, ink)
    bottom = _box(draw, (1200, 1240), items[-1], body, small, ink, fill, 800)
    for center, box in zip(centers, boxes):
        _arrow(draw, center, (1200, 1320), box, bottom, ink)


def _draw_habitat(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    cx, cy = 1200, 850
    draw.ellipse(
        (cx - 210, cy - 210, cx + 210, cy + 210), fill=(204, 207, 155), outline=green, width=8
    )
    for dx, dy in ((-95, -30), (10, -95), (80, 55)):
        draw.line((cx + dx, cy + 120, cx + dx, cy + dy), fill=green, width=8)
        draw.ellipse(
            (cx + dx - 35, cy + dy - 35, cx + dx + 35, cy + dy + 35),
            fill=accent,
            outline=ink,
            width=3,
        )
    centers = ((460, 470), (1940, 470), (460, 1210), (1940, 1210))
    for item, center in zip(spec["items"], centers):
        draw.line((cx, cy, center[0], center[1]), fill=soil, width=4)
        _box(draw, center, item, body, small, ink, fill, 590)


def _draw_plant_spec(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    _draw_plant(draw, ink, green, soil, accent)
    anchors = ((410, 380), (410, 760), (1990, 680), (420, 1200), (1990, 1190))
    for item, center in zip(spec["items"], anchors):
        _box(draw, center, item, body, small, ink, fill, 520)


def _draw_flower_spec(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    _draw_flower(draw, ink, green, accent)
    anchors = ((420, 420), (1980, 420), (420, 1190), (1980, 1190))
    for item, center in zip(spec["items"], anchors):
        _box(draw, center, item, body, small, ink, fill, 540)


def _draw_seed_tray(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    x0, y0, x1, y1 = 380, 830, 2020, 1270
    draw.rounded_rectangle((x0, y0, x1, y1), radius=24, fill=(205, 186, 148), outline=soil, width=8)
    for i in range(4):
        x = x0 + 45 + i * 390
        draw.rounded_rectangle(
            (x, y0 + 55, x + 330, y1 - 55), radius=18, fill=fill, outline=ink, width=4
        )
        draw.line((x + 165, y0 + 250, x + 165, y0 + 45), fill=green, width=9)
        draw.ellipse((x + 95, y0 + 100, x + 165, y0 + 155), fill=green)
        draw.ellipse((x + 165, y0 + 145, x + 235, y0 + 200), fill=green)
    for item, center in zip(
        spec["items"],
        ((330, 470), (910, 470), (1490, 470), (2070, 470)),
    ):
        _box(draw, center, item, body, small, ink, fill, 520)


def _draw_stem_spec(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    cx = 1180
    draw.line((cx, 390, cx, 1260), fill=green, width=14)
    for y, side in ((570, -1), (750, 1), (920, -1)):
        draw.ellipse(
            (cx + side * 175 - 75, y - 45, cx + side * 175 + 75, y + 45),
            fill=(183, 202, 145),
            outline=green,
            width=5,
        )
        draw.line((cx, y, cx + side * 155, y), fill=green, width=5)
        draw.ellipse((cx - 18, y - 18, cx + 18, y + 18), fill=accent)
    draw.line((cx - 60, 1260, cx + 60, 1260), fill=soil, width=8)
    for item, center in zip(spec["items"], ((420, 440), (1980, 570), (420, 1000), (1980, 1100))):
        _box(draw, center, item, body, small, ink, fill, 590)


def _draw_trellis(spec, draw, fonts, colours, fill):
    title, body, small = fonts
    ink, _, green, soil, accent = colours
    x0, x1, y0, y1 = 760, 1660, 350, 1350
    for x in (x0, x1):
        draw.line((x, y0, x, y1), fill=soil, width=12)
    for y in range(y0 + 80, y1, 150):
        draw.line((x0, y, x1, y), fill=soil, width=5)
    for x in range(x0 + 100, x1, 150):
        draw.line((x, y0, x, y1), fill=soil, width=5)
    points = ((1000, 1300), (1040, 1100), (980, 900), (1100, 730), (1020, 500), (1230, 420))
    draw.line(points, fill=green, width=13, joint="curve")
    for item, center in zip(spec["items"], ((420, 410), (1980, 580), (420, 1050), (1980, 1190))):
        _box(draw, center, item, body, small, ink, fill, 570)


def render(spec: dict, output: Path, style_id: str = "edwardian-watercolour") -> dict:
    validate(spec)
    configuration = load_style_configuration()
    configuration.get_style(style_id)
    figure_style = configuration.shared["figure_rendering"]
    paper = tuple(figure_style["paper_rgb"])
    ink = _rgb(configuration.shared["palette"][figure_style["ink_palette"]])
    accent = _rgb(configuration.shared["palette"][figure_style["fill_palette"]])
    green = _rgb(configuration.shared["palette"].get("botanical_green", "#52664e"))
    soil = _rgb(configuration.shared["palette"].get("earth_brown", "#80684a"))
    fill = tuple(round(p * 0.82 + a * 0.18) for p, a in zip(paper, accent))
    image = Image.new("RGB", SIZE, paper)
    draw = ImageDraw.Draw(image)
    title_font = ImageFont.truetype(str(FONTS / "IndieFlower-Regular.ttf"), 88)
    body = ImageFont.truetype(str(FONTS / "ArchitectsDaughter-Regular.ttf"), 70)
    small = ImageFont.truetype(str(FONTS / "ArchitectsDaughter-Regular.ttf"), 64)
    tiny = ImageFont.truetype(str(FONTS / "ArchitectsDaughter-Regular.ttf"), 52)
    draw.text((SIZE[0] / 2, 90), spec["title"], font=title_font, fill=ink, anchor="mm")
    colours = (ink, small, green, soil, accent)
    painter = {
        "comparison": lambda: _draw_comparison(
            spec, draw, (title_font, body, small), colours, fill
        ),
        "cross_section": lambda: _draw_cross_section(
            spec, draw, (title_font, body, small), colours, fill
        ),
        "cycle": lambda: _draw_cycle(spec, draw, (title_font, body, small), colours, fill),
        "flower": lambda: _draw_flower_spec(spec, draw, (title_font, body, small), colours, fill),
        "flowchart": lambda: _draw_flowchart(spec, draw, (title_font, body, small), colours, fill),
        "grid": lambda: _draw_grid(draw, (title_font, body, small), colours, fill),
        "habitat": lambda: _draw_habitat(spec, draw, (title_font, body, small), colours, fill),
        "measurement": lambda: _draw_measurement(draw, (title_font, body, small), colours, fill),
        "plant": lambda: _draw_plant_spec(spec, draw, (title_font, body, small), colours, fill),
        "seed_tray": lambda: _draw_seed_tray(spec, draw, (title_font, body, small), colours, fill),
        "sequence": lambda: _draw_sequence(spec, draw, (title_font, body, small), colours, fill),
        "site_map": lambda: _draw_site_map(spec, draw, (title_font, body, small), colours, fill),
        "field_record": lambda: _draw_field_record(
            spec, draw, (title_font, body, small), colours, fill
        ),
        "stem": lambda: _draw_stem_spec(spec, draw, (title_font, body, small), colours, fill),
        "timeline": lambda: _draw_sequence(spec, draw, (title_font, body, small), colours, fill),
        "trellis": lambda: _draw_trellis(spec, draw, (title_font, body, small), colours, fill),
        "triangle": lambda: _draw_triangle(spec, draw, (title_font, body, small), colours),
    }
    painter[spec["kind"]]()
    footer_y = SIZE[1] - 110
    draw.line((100, footer_y - 20, SIZE[0] - 100, footer_y - 20), fill=accent, width=3)
    source_state = (
        "source review required"
        if any(s["review_status"] != "reviewed" for s in spec["sources"])
        else "sources reviewed"
    )
    _paragraph(
        draw,
        f"{spec['figure_id']} · {spec['chapter']} · {source_state}",
        (SIZE[0] / 2, footer_y + 42),
        tiny,
        ink,
        SIZE[0] - 200,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    image.save(output, format="PNG", dpi=(300, 300))
    image_hash = hashlib.sha256(output.read_bytes()).hexdigest()
    sources_complete = bool(spec["sources"]) and all(
        source["review_status"] == "reviewed" for source in spec["sources"]
    )
    sidecar = {
        "asset_id": spec["figure_id"],
        "figure_id": spec["figure_id"],
        "file": output.name,
        "image_sha256": image_hash,
        "spec_sha256": hashlib.sha256(json.dumps(spec, sort_keys=True).encode()).hexdigest(),
        "generator": "gardening.figures.diagrams (deterministic)",
        "creator": "Errington Gardening Encyclopedia technical illustration pipeline",
        "generation_provider": "local_deterministic_renderer",
        "model_identifier": None,
        "prompt_version": None,
        "rights_basis": "Programmatically drawn schematic; no third-party image input used.",
        "alt_text": spec["alt_text"],
        "caption": spec["caption"],
        "chapter": spec["chapter"],
        "sources": spec["sources"],
        "sources_complete": sources_complete,
        "source_review_status": (
            "reviewed" if sources_complete else "search_result_only_or_pending"
        ),
        "status": "candidate-pending-review",
        "approval_status": "not-approved",
        "publication_eligible": False,
        "reviewer": None,
        "review_date": None,
        "review_notes": None,
        "art_direction": {
            "style_id": style_id,
            "style_version": configuration.style_version,
            "configuration_sha256": configuration.source_sha256,
        },
        "pixel_dimensions": list(SIZE),
        "file_format": "PNG",
        "dpi_metadata": [300, 300],
        "note": (
            "Diagram is a technical candidate. Scientific source content and visual "
            "accuracy require independent review; this render does not approve it."
        ),
    }
    output.with_suffix(".json").write_text(
        json.dumps(sidecar, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    return sidecar
