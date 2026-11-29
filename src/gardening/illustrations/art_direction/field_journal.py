def field_journal_text(style_id: str) -> str | None:
    if style_id != "edwardian-field-journal":
        return None
    return (
        "FIELD-JOURNAL TREATMENT: retain an observational, economical field-sketch "
        "character; no faux handwriting or generated notes."
    )
