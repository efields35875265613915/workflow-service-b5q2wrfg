"""Formatting utilities for the workflow service."""

from __future__ import annotations

import re
import unicodedata
from datetime import datetime, timezone


def format_timestamp(dt: datetime, include_time: bool = True) -> str:
    """Format a datetime for display.

    Args:
        dt: The datetime to format.
        include_time: Whether to include the time component.

    Returns:
        Formatted string like "2024-01-15 14:30 UTC" or "2024-01-15".
    """
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    if include_time:
        return dt.strftime("%Y-%m-%d %H:%M UTC")
    return dt.strftime("%Y-%m-%d")


def format_duration(seconds: float) -> str:
    """Format a duration in seconds to a human-readable string.

    Examples:
        format_duration(30) -> "30s"
        format_duration(90) -> "1m 30s"
        format_duration(3661) -> "1h 1m 1s"
        format_duration(86400) -> "1d 0h 0m"
        format_duration(90061) -> "1d 1h 1m"
    """
    if seconds < 0:
        return "0s"

    seconds = int(seconds)
    if seconds == 0:
        return "0s"

    days = seconds // 86400
    remaining = seconds % 86400
    hours = remaining // 3600
    remaining = remaining % 3600
    minutes = remaining // 60
    secs = remaining % 60

    if days > 0:
        return f"{days}d {hours}h {minutes}m"
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to a maximum length, adding a suffix if truncated.

    Args:
        text: The text to truncate.
        max_length: Maximum length of the result (including suffix).
        suffix: String to append when truncating.

    Returns:
        The truncated text.
    """
    if max_length < len(suffix) + 1:
        raise ValueError(
            f"max_length ({max_length}) must be greater than suffix length ({len(suffix)})"
        )
    if len(text) <= max_length:
        return text
    return text[: max_length - len(suffix)] + suffix


def slugify(text: str, max_length: int = 100) -> str:
    """Convert text to a URL-friendly slug.

    Args:
        text: The text to slugify.
        max_length: Maximum length of the resulting slug.

    Returns:
        A lowercase, hyphen-separated slug.
    """
    normalized = unicodedata.normalize("NFKD", text)
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    lowered = ascii_text.lower()
    slug = re.sub(r"[^\w\s-]", "", lowered)
    slug = re.sub(r"[-\s]+", "-", slug).strip("-")
    if len(slug) > max_length:
        slug = slug[:max_length].rstrip("-")
    return slug
