"""Validation utilities for the workflow service."""

from __future__ import annotations

import re
from datetime import datetime

from workflow_service.models.task import TaskPriority

_NAME_PATTERN = re.compile(r"^[\w\s\-\.]{1,200}$")
_MAX_DESCRIPTION_LENGTH = 5000


def validate_name(name: str) -> str:
    """Validate and normalize a name field.

    Returns the stripped name if valid, raises ValueError otherwise.
    """
    stripped = name.strip()
    if not stripped:
        raise ValueError("Name cannot be empty")
    if len(stripped) > 200:
        raise ValueError(f"Name too long ({len(stripped)} chars, max 200)")
    if not _NAME_PATTERN.match(stripped):
        raise ValueError(
            f"Name contains invalid characters: '{stripped}'. "
            "Only word characters, spaces, hyphens, and dots are allowed."
        )
    return stripped


def validate_description(description: str) -> str:
    """Validate and normalize a description field.

    Returns the stripped description if valid, raises ValueError otherwise.
    """
    stripped = description.strip()
    if len(stripped) > _MAX_DESCRIPTION_LENGTH:
        raise ValueError(
            f"Description too long ({len(stripped)} chars, max {_MAX_DESCRIPTION_LENGTH})"
        )
    return stripped


def validate_priority(value: int | str) -> TaskPriority:
    """Validate and convert a priority value.

    Accepts integer (1-4) or string name (low, medium, high, critical).
    """
    if isinstance(value, int):
        try:
            return TaskPriority(value)
        except ValueError:
            raise ValueError(f"Invalid priority value: {value}. Must be 1-4.") from None
    if isinstance(value, str):
        upper = value.strip().upper()
        try:
            return TaskPriority[upper]
        except KeyError:
            valid = ", ".join(p.name.lower() for p in TaskPriority)
            raise ValueError(f"Invalid priority name: '{value}'. Valid values: {valid}") from None
    raise TypeError(f"Priority must be int or str, got {type(value).__name__}")


def validate_date_range(
    start: datetime | None, end: datetime | None
) -> tuple[datetime | None, datetime | None]:
    """Validate that a date range is consistent.

    Returns the (start, end) tuple if valid, raises ValueError otherwise.
    """
    if start is not None and end is not None:
        if end < start:
            raise ValueError(
                f"End date ({end.isoformat()}) cannot be before start date ({start.isoformat()})"
            )
    return start, end
