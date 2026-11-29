from gardening.illustrations.art_direction.style_validation import StyleConfiguration


def palette_text(configuration: StyleConfiguration, style: dict) -> str:
    palette = configuration.shared["palette"]
    return ", ".join(
        f"{name.replace('_', ' ')} {palette[name]}" for name in style["palette"]
    )
