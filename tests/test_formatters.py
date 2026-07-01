"""Tests for the formatters utility module."""

from datetime import datetime, timezone

import pytest

from workflow_service.utils.formatters import (
    format_duration,
    format_timestamp,
    slugify,
    truncate_text,
)


class TestFormatTimestamp:
    def test_with_time(self):
        dt = datetime(2024, 3, 15, 14, 30, 0, tzinfo=timezone.utc)
        assert format_timestamp(dt) == "2024-03-15 14:30 UTC"

    def test_without_time(self):
        dt = datetime(2024, 3, 15, 14, 30, 0, tzinfo=timezone.utc)
        assert format_timestamp(dt, include_time=False) == "2024-03-15"

    def test_naive_datetime_treated_as_utc(self):
        dt = datetime(2024, 1, 1, 0, 0, 0)
        result = format_timestamp(dt)
        assert "UTC" in result
        assert result == "2024-01-01 00:00 UTC"


class TestFormatDuration:
    def test_zero(self):
        assert format_duration(0) == "0s"

    def test_negative(self):
        assert format_duration(-5) == "0s"

    def test_seconds_only(self):
        assert format_duration(30) == "30s"

    def test_minutes_and_seconds(self):
        assert format_duration(90) == "1m 30s"

    def test_hours_minutes_seconds(self):
        assert format_duration(3661) == "1h 1m 1s"

    def test_days(self):
        assert format_duration(86400) == "1d 0h 0m"

    def test_days_hours_minutes(self):
        assert format_duration(90061) == "1d 1h 1m"

    def test_fractional_truncated(self):
        assert format_duration(30.7) == "30s"

    def test_exact_minute(self):
        assert format_duration(60) == "1m 0s"

    def test_exact_hour(self):
        assert format_duration(3600) == "1h 0m 0s"


class TestTruncateText:
    def test_short_text_unchanged(self):
        assert truncate_text("hello", max_length=100) == "hello"

    def test_exact_length_unchanged(self):
        assert truncate_text("hello", max_length=5) == "hello"

    def test_truncated_with_suffix(self):
        assert truncate_text("hello world!", max_length=8) == "hello..."

    def test_custom_suffix(self):
        assert truncate_text("hello world!", max_length=10, suffix="~") == "hello wor~"

    def test_max_length_too_small_raises(self):
        with pytest.raises(ValueError, match="must be greater than suffix"):
            truncate_text("hello", max_length=2)

    def test_empty_string(self):
        assert truncate_text("", max_length=10) == ""


class TestSlugify:
    def test_simple(self):
        assert slugify("Hello World") == "hello-world"

    def test_special_characters(self):
        assert slugify("Hello, World!") == "hello-world"

    def test_multiple_spaces(self):
        assert slugify("hello   world") == "hello-world"

    def test_unicode(self):
        assert slugify("cafe\u0301") == "cafe"

    def test_max_length(self):
        result = slugify("a very long project name", max_length=10)
        assert len(result) <= 10

    def test_trailing_hyphen_stripped(self):
        result = slugify("hello world and", max_length=12)
        assert not result.endswith("-")

    def test_already_slugified(self):
        assert slugify("hello-world") == "hello-world"

    def test_empty_after_processing(self):
        assert slugify("!!!") == ""
