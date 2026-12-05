from gardening.illustrations.historical_label_audit import suspected_cross_labels


def test_cross_label_screen_flags_ocr_variants_without_approving_identity():
    hits = [
        {"text": "Hyacinth", "confidence": 0.99, "box": []},
        {"text": "Gladialus Seeds", "confidence": 0.95, "box": []},
        {"text": "Seed Capsule", "confidence": 0.99, "box": []},
    ]
    flags = suspected_cross_labels(hits, "Hyacinth", {"Hyacinth", "Gladiolus", "Camassia"})
    assert len(flags) == 1
    assert flags[0]["possible_other_names"] == ["Gladiolus"]


def test_cross_label_screen_flags_exact_other_name():
    hits = [{"text": "Camassia Seeds", "confidence": 0.98, "box": []}]
    assert suspected_cross_labels(hits, "Tulip", {"Tulip", "Camassia"})[0][
        "possible_other_names"
    ] == ["Camassia"]
