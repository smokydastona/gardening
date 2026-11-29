from gardening.illustrations.art_direction.style_validation import StyleConfiguration


def composition_text(configuration: StyleConfiguration) -> str:
    return f"COMPOSITION: {configuration.shared['composition']}"
