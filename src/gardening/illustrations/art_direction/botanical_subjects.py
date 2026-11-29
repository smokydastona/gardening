from dataclasses import dataclass
from enum import StrEnum
from typing import Mapping


class SubjectKind(StrEnum):
    BOTANICAL_PLATE = "botanical_plate"
    ANATOMY = "anatomy"
    ROOT_SYSTEM = "root_system"
    SEED_AND_GERMINATION = "seed_and_germination"
    GROWTH_STAGES = "growth_stages"
    DISEASE_OR_PEST = "disease_or_pest"
    GARDEN_DESIGN = "garden_design"
    HORTICULTURAL_INSTRUCTION = "horticultural_instruction"
    FIELD_JOURNAL = "field_journal"
    EDUCATIONAL_DIAGRAM = "educational_diagram"


@dataclass(frozen=True)
class IllustrationSubject:
    name: str
    accepted_name: str
    morphology: Mapping[str, str]
    kind: SubjectKind = SubjectKind.BOTANICAL_PLATE
    authority: str = ""
    cultivar_or_group: str = ""
    uncertainty: str = ""


def _required(value: str, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field} must be a non-empty string")
    return value.strip()


def _optional(value: str, field: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field} must be a string")
    return value.strip()


def subject_text(subject: IllustrationSubject) -> str:
    name = _required(subject.name, "subject.name")
    accepted = _required(subject.accepted_name, "subject.accepted_name")
    try:
        kind = SubjectKind(subject.kind)
    except ValueError as error:
        raise ValueError(f"Unknown illustration subject kind: {subject.kind!r}") from error
    if not isinstance(subject.morphology, Mapping):
        raise ValueError("subject.morphology must be a mapping")
    lines = [
        f"SUBJECT: {name}",
        f"ACCEPTED BOTANICAL NAME: {accepted}",
        f"ILLUSTRATION TYPE: {kind.value.replace('_', ' ')}",
    ]
    authority = _optional(subject.authority, "subject.authority")
    cultivar = _optional(subject.cultivar_or_group, "subject.cultivar_or_group")
    uncertainty = _optional(subject.uncertainty, "subject.uncertainty")
    if authority:
        lines.append(f"TAXONOMIC AUTHORITY: {authority}")
    if cultivar:
        lines.append(f"CULTIVAR OR GROUP: {cultivar}")
    morphology: list[tuple[str, str]] = []
    for label, value in subject.morphology.items():
        if not isinstance(label, str) or not isinstance(value, str):
            raise ValueError("Morphology labels and statements must be strings")
        if label.strip() and value.strip():
            morphology.append((label.strip(), value.strip()))
    if not morphology:
        raise ValueError("At least one reviewed morphology statement is required")
    lines.append("REVIEWED MORPHOLOGY EVIDENCE (depict only these stated features):")
    lines.extend(
        f"- {label}: {value}" for label, value in sorted(morphology, key=lambda item: item[0])
    )
    if uncertainty:
        lines.append(f"EXPLICIT UNCERTAINTY: {uncertainty}")
    return "\n".join(lines)
