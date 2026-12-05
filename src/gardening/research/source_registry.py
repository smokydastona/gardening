"""Candidate and production source record policy helpers."""

from __future__ import annotations

from urllib.parse import urlsplit


def independence_key(source: dict) -> str:
    """Return a human-assigned publishing-entity key; hostnames are not independence proof."""
    value = source.get("independence_key")
    return value.strip().casefold() if isinstance(value, str) else ""


def candidate_to_source(candidate: dict) -> None:
    """Prevent accidental promotion through generic field copying."""
    raise PermissionError(
        "Candidate sources cannot be promoted automatically; inspect and enter an approved source record."
    )


def host(url: str) -> str:
    return (urlsplit(url).hostname or "").casefold()
