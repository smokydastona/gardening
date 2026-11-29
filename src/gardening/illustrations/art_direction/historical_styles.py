from gardening.illustrations.art_direction.style_validation import (
    StyleConfiguration,
    load_style_configuration,
)


def available_styles(configuration: StyleConfiguration | None = None) -> tuple[str, ...]:
    config = configuration or load_style_configuration()
    return tuple(sorted(config.styles))
