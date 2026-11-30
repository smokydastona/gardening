from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Any


class StyleConfigurationError(ValueError):
    """Raised when an art-direction configuration is invalid."""


@dataclass(frozen=True)
class StyleConfiguration:
    schema_version: int
    style_version: str
    shared: dict[str, Any]
    styles: dict[str, dict[str, Any]]
    source_sha256: str | None = None

    def get_style(self, style_id: str) -> dict[str, Any]:
        try:
            return self.styles[style_id]
        except KeyError as error:
            choices = ", ".join(sorted(self.styles))
            raise StyleConfigurationError(
                f"Unknown illustration style {style_id!r}; choose from: {choices}"
            ) from error


_STYLE_ID = re.compile(r"^[a-z][a-z0-9-]*$")
_HEX_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def validate_style_configuration(data: Any) -> StyleConfiguration:
    if (
        not isinstance(data, dict)
        or isinstance(data.get("schema_version"), bool)
        or data.get("schema_version") != 1
    ):
        raise StyleConfigurationError("Style configuration schema_version must be 1")
    version = data.get("style_version")
    if not isinstance(version, str) or not version.strip():
        raise StyleConfigurationError("style_version must be a non-empty string")
    shared = data.get("shared")
    styles = data.get("styles")
    if not isinstance(shared, dict) or not isinstance(styles, dict) or not styles:
        raise StyleConfigurationError("shared and non-empty styles objects are required")

    paper = shared.get("paper")
    palette = shared.get("palette")
    composition = shared.get("composition")
    negative = shared.get("negative_constraints")
    print_settings = shared.get("print")
    figure_rendering = shared.get("figure_rendering")
    if not isinstance(paper, str) or not paper.strip():
        raise StyleConfigurationError("shared.paper must be a non-empty string")
    if not isinstance(composition, str) or not composition.strip():
        raise StyleConfigurationError("shared.composition must be a non-empty string")
    if (
        not isinstance(negative, list)
        or not negative
        or not all(isinstance(item, str) and item.strip() for item in negative)
    ):
        raise StyleConfigurationError("shared.negative_constraints must be non-empty strings")
    if not isinstance(palette, dict) or not palette:
        raise StyleConfigurationError("shared.palette must be a non-empty object")
    for name, value in palette.items():
        if (
            not isinstance(name, str)
            or not isinstance(value, str)
            or not _HEX_COLOR.fullmatch(value)
        ):
            raise StyleConfigurationError(f"Invalid palette colour: {name!r}")

    if not isinstance(print_settings, dict):
        raise StyleConfigurationError("shared.print must be an object")
    width, height, dpi = (
        print_settings.get("width"),
        print_settings.get("height"),
        print_settings.get("dpi_metadata"),
    )
    if not all(
        isinstance(value, int) and not isinstance(value, bool) and value > 0
        for value in (width, height, dpi)
    ):
        raise StyleConfigurationError(
            "Print width, height, and DPI metadata must be positive integers"
        )
    if width * 3 != height * 2:
        raise StyleConfigurationError("Print dimensions must use portrait 2:3 aspect ratio")
    if not isinstance(figure_rendering, dict):
        raise StyleConfigurationError("shared.figure_rendering must be an object")
    paper_rgb = figure_rendering.get("paper_rgb")
    if (
        not isinstance(paper_rgb, list)
        or len(paper_rgb) != 3
        or any(
            isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= 255
            for value in paper_rgb
        )
    ):
        raise StyleConfigurationError("figure paper_rgb must contain three 0–255 integers")
    for key in ("ink_palette", "fill_palette"):
        if figure_rendering.get(key) not in palette:
            raise StyleConfigurationError(f"figure {key} must name a configured palette colour")

    for style_id, style in styles.items():
        if not isinstance(style_id, str) or not _STYLE_ID.fullmatch(style_id):
            raise StyleConfigurationError(f"Invalid style id: {style_id!r}")
        if not isinstance(style, dict):
            raise StyleConfigurationError(f"Style {style_id!r} must be an object")
        for field in ("label", "period", "technique", "subject_treatment"):
            if not isinstance(style.get(field), str) or not style[field].strip():
                raise StyleConfigurationError(f"Style {style_id!r} requires {field}")
        colours = style.get("palette")
        if (
            not isinstance(colours, list)
            or not colours
            or not all(isinstance(name, str) and name in palette for name in colours)
        ):
            raise StyleConfigurationError(f"Style {style_id!r} has an unknown or empty palette")

    return StyleConfiguration(
        schema_version=1,
        style_version=version.strip(),
        shared=shared,
        styles=styles,
    )


def load_style_configuration(path: Path | None = None) -> StyleConfiguration:
    try:
        contents = (
            path.read_text(encoding="utf-8")
            if path is not None
            else files("gardening.illustrations.art_direction")
            .joinpath("styles.json")
            .read_text(encoding="utf-8")
        )
        configuration = validate_style_configuration(json.loads(contents))
        return StyleConfiguration(
            schema_version=configuration.schema_version,
            style_version=configuration.style_version,
            shared=configuration.shared,
            styles=configuration.styles,
            source_sha256=hashlib.sha256(contents.encode("utf-8")).hexdigest(),
        )
    except (OSError, json.JSONDecodeError) as error:
        raise StyleConfigurationError(f"Cannot load illustration styles: {error}") from error
