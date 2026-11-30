"""Load source-attributed practical profiles without changing verification status."""

import json
from datetime import date
from pathlib import Path


FIELDS = ("scope", "plant", "care", "harvest", "watch", "regional", "source_title", "source_url")
REVIEW_STATUSES = {"AI-researched", "AI-reviewed", "Owner-reviewed"}
OWNER_ATTESTATION = "I checked the cited sources and accept this profile."


def practical_profile_status(profile: dict[str, str]) -> str:
    return profile.get("review_status", "AI-researched")


def _valid_date(value: object) -> bool:
    if not isinstance(value, str):
        return False
    try:
        date.fromisoformat(value)
    except ValueError:
        return False
    return True


def _nonempty(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def load_practical_profiles(base_dir: Path) -> dict[str, dict[str, str]]:
    path = base_dir / "data" / "practical_plant_profiles.json"
    if not path.exists():
        return {}
    profiles = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(profiles, dict):
        raise ValueError(f"{path}: expected an object keyed by plant ID")
    for plant_id, profile in profiles.items():
        if not isinstance(profile, dict) or any(
            not isinstance(profile.get(field), str) or not profile[field].strip()
            for field in FIELDS
        ):
            raise ValueError(f"{path}: incomplete practical profile for {plant_id}")
        status = practical_profile_status(profile)
        if not isinstance(status, str) or status not in REVIEW_STATUSES:
            raise ValueError(f"{path}: invalid review status for {plant_id}")
        if status == "AI-reviewed" and not _valid_date(profile.get("ai_review_date")):
            raise ValueError(f"{path}: missing AI review date for {plant_id}")
        if status == "Owner-reviewed" and (
            not _nonempty(profile.get("owner_reviewer"))
            or not _valid_date(profile.get("owner_review_date"))
            or profile.get("owner_attestation") != OWNER_ATTESTATION
        ):
            raise ValueError(f"{path}: missing owner review evidence for {plant_id}")
    return profiles
