"""Tests for the validators utility module."""

from datetime import datetime, timezone

import pytest

from workflow_service.models.task import TaskPriority
from workflow_service.utils.validators import (
    validate_date_range,
    validate_description,
    validate_name,
    validate_priority,
)


class TestValidateName:
    def test_valid_name(self):
        assert validate_name("My Project") == "My Project"

    def test_strips_whitespace(self):
        assert validate_name("  hello  ") == "hello"

    def test_empty_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_name("")

    def test_whitespace_only_raises(self):
        with pytest.raises(ValueError, match="cannot be empty"):
            validate_name("   ")

    def test_too_long_raises(self):
        with pytest.raises(ValueError, match="too long"):
            validate_name("a" * 201)

    def test_max_length_ok(self):
        result = validate_name("a" * 200)
        assert len(result) == 200

    def test_invalid_chars_raises(self):
        with pytest.raises(ValueError, match="invalid characters"):
            validate_name("project@#!")

    def test_hyphens_and_dots_allowed(self):
        assert validate_name("my-project.v2") == "my-project.v2"

    def test_underscores_allowed(self):
        assert validate_name("my_project") == "my_project"


class TestValidateDescription:
    def test_valid_description(self):
        assert validate_description("A simple description") == "A simple description"

    def test_strips_whitespace(self):
        assert validate_description("  desc  ") == "desc"

    def test_empty_is_valid(self):
        assert validate_description("") == ""

    def test_too_long_raises(self):
        with pytest.raises(ValueError, match="too long"):
            validate_description("x" * 5001)

    def test_max_length_ok(self):
        result = validate_description("x" * 5000)
        assert len(result) == 5000


class TestValidatePriority:
    def test_int_low(self):
        assert validate_priority(1) == TaskPriority.LOW

    def test_int_medium(self):
        assert validate_priority(2) == TaskPriority.MEDIUM

    def test_int_high(self):
        assert validate_priority(3) == TaskPriority.HIGH

    def test_int_critical(self):
        assert validate_priority(4) == TaskPriority.CRITICAL

    def test_int_invalid_raises(self):
        with pytest.raises(ValueError, match="Must be 1-4"):
            validate_priority(5)

    def test_int_zero_raises(self):
        with pytest.raises(ValueError, match="Must be 1-4"):
            validate_priority(0)

    def test_string_low(self):
        assert validate_priority("low") == TaskPriority.LOW

    def test_string_uppercase(self):
        assert validate_priority("HIGH") == TaskPriority.HIGH

    def test_string_mixed_case(self):
        assert validate_priority("Medium") == TaskPriority.MEDIUM

    def test_string_with_whitespace(self):
        assert validate_priority("  critical  ") == TaskPriority.CRITICAL

    def test_string_invalid_raises(self):
        with pytest.raises(ValueError, match="Invalid priority name"):
            validate_priority("urgent")

    def test_wrong_type_raises(self):
        with pytest.raises(TypeError, match="must be int or str"):
            validate_priority(3.14)


class TestValidateDateRange:
    def test_valid_range(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        end = datetime(2024, 12, 31, tzinfo=timezone.utc)
        result = validate_date_range(start, end)
        assert result == (start, end)

    def test_same_date_ok(self):
        dt = datetime(2024, 6, 15, tzinfo=timezone.utc)
        result = validate_date_range(dt, dt)
        assert result == (dt, dt)

    def test_end_before_start_raises(self):
        start = datetime(2024, 12, 31, tzinfo=timezone.utc)
        end = datetime(2024, 1, 1, tzinfo=timezone.utc)
        with pytest.raises(ValueError, match="cannot be before"):
            validate_date_range(start, end)

    def test_none_start(self):
        end = datetime(2024, 12, 31, tzinfo=timezone.utc)
        result = validate_date_range(None, end)
        assert result == (None, end)

    def test_none_end(self):
        start = datetime(2024, 1, 1, tzinfo=timezone.utc)
        result = validate_date_range(start, None)
        assert result == (start, None)

    def test_both_none(self):
        result = validate_date_range(None, None)
        assert result == (None, None)
