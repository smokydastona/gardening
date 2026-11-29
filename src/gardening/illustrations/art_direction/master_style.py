from gardening.illustrations.art_direction.style_validation import StyleConfiguration


def version_text(configuration: StyleConfiguration) -> str:
    return (
        f"ART-DIRECTION VERSION: {configuration.style_version}\n"
        f"STYLE CONFIGURATION SHA-256: {configuration.source_sha256 or 'not available'}"
    )
