from gardening.illustrations.art_direction.style_validation import StyleConfiguration
from gardening.illustrations.art_direction.typography import lettering_constraints


def constraint_text(configuration: StyleConfiguration) -> str:
    constraints = [
        item
        for item in configuration.shared["negative_constraints"]
        if not item.startswith("No generated lettering")
    ]
    constraints.append(lettering_constraints())
    return "\n".join(f"- {item}" for item in constraints)
