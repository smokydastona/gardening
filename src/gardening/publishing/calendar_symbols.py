"""Source pictograms from the supplied calendar and their documented meanings.

Meanings come only from the source's own "Full Icon Legend" (``ERRINGTON_CALENDAR_FULL_TEXT.md``, pages 2-3).
No emoji font is bundled, so glyphs are shown as legend-labelled text tokens; the source rows are never modified.
"""

from __future__ import annotations

import re

# (glyph, short label shown in print, source legend meaning)
SOURCE_LEGEND = (
    ("🌍", "Indoor sow", "Start seeds under lights indoors"),
    ("🌿", "Direct sow", "Sow directly into garden soil"),
    ("🌍→🌍", "Transplant", "Move starts from indoors to garden"),
    ("🌾", "Harvest", "Crop is ready to pick"),
    ("🌸", "Bloom", "Plant is in flower"),
    ("❄", "Frost risk", "Protect tender plants; frost possible"),
    ("✄", "Prune / deadhead", "Cut back for health or more blooms"),
    ("🍅", "Plant bulb / tuber", "Plant underground storage organs"),
    ("🌲", "Overwinter / mulch", "Protect crowns with straw or mulch"),
)
LABELS = {glyph: label for glyph, label, _ in SOURCE_LEGEND}
EXTRA_GLYPHS = (
    "💡",
    "📖",
    "📌",
    "🏞",
    "✓",
    "⚠",
)  # present in source pages but not part of the action legend


def tokenize(text: str) -> str:
    """Replace source pictograms with bracketed legend labels (display only)."""
    text = re.sub(r"🌍\s*(?:→\s*)?🌍", "[Transplant]", text)
    for glyph, label in LABELS.items():
        if glyph != "🌍→🌍":
            text = text.replace(glyph, f"[{label}]")
    for glyph in EXTRA_GLYPHS:
        text = text.replace(glyph, " ")
    return " ".join(text.split())


def glyphs_in(text: str) -> list[str]:
    return [glyph for glyph in LABELS if glyph != "🌍→🌍" and glyph in text]
