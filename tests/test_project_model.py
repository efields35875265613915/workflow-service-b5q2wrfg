"""Tests for the Project model."""

import pytest

from workflow_service.models.project import Project, ProjectStatus


class TestProjectCreation:
    def test_default_status_is_draft(self):
        p = Project(name="Test")
        assert p.status == ProjectStatus.DRAFT

    def test_name_is_set(self):
        p = Project(name="My Project")
        assert p.name == "My Project"

    def test_id_is_generated(self):
        p = Project(name="Test")
        assert p.id is not None
        assert len(p.id) > 0

    def test_default_fields(self):
        p = Project(name="Test")
        assert p.description == ""
        assert p.owner == ""
        assert p.tags == []
        assert p.metadata == {}

    def test_unique_ids(self):
        p1 = Project(name="A")
        p2 = Project(name="B")
        assert p1.id != p2.id


class TestProjectActivate:
    def test_activate_from_draft(self):
        p = Project(name="Test")
        p.activate()
        assert p.status == ProjectStatus.ACTIVE

    def test_activate_from_on_hold(self):
        p = Project(name="Test", status=ProjectStatus.ON_HOLD)
        p.activate()
        assert p.status == ProjectStatus.ACTIVE

    def test_cannot_activate_archived(self):
        p = Project(name="Test", status=ProjectStatus.ARCHIVED)
        with pytest.raises(ValueError, match="Cannot activate an archived"):
            p.activate()

    def test_cannot_activate_completed(self):
        p = Project(name="Test", status=ProjectStatus.COMPLETED)
        with pytest.raises(ValueError, match="Cannot activate a completed"):
            p.activate()


class TestProjectComplete:
    def test_complete_active(self):
        p = Project(name="Test", status=ProjectStatus.ACTIVE)
        p.complete()
        assert p.status == ProjectStatus.COMPLETED

    def test_cannot_complete_non_active(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="Only active projects"):
            p.complete()


class TestProjectArchive:
    def test_archive_completed(self):
        p = Project(name="Test", status=ProjectStatus.COMPLETED)
        p.archive()
        assert p.status == ProjectStatus.ARCHIVED

    def test_archive_draft(self):
        p = Project(name="Test")
        p.archive()
        assert p.status == ProjectStatus.ARCHIVED

    def test_cannot_archive_active(self):
        p = Project(name="Test", status=ProjectStatus.ACTIVE)
        with pytest.raises(ValueError, match="Cannot archive an active"):
            p.archive()


class TestProjectHold:
    def test_hold_active(self):
        p = Project(name="Test", status=ProjectStatus.ACTIVE)
        p.hold()
        assert p.status == ProjectStatus.ON_HOLD

    def test_cannot_hold_non_active(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="Only active projects"):
            p.hold()


class TestProjectResume:
    def test_resume_on_hold(self):
        p = Project(name="Test", status=ProjectStatus.ON_HOLD)
        p.resume()
        assert p.status == ProjectStatus.ACTIVE

    def test_cannot_resume_non_hold(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="Only on-hold projects"):
            p.resume()


class TestProjectTags:
    def test_add_tag(self):
        p = Project(name="Test")
        p.add_tag("backend")
        assert "backend" in p.tags

    def test_add_tag_normalized(self):
        p = Project(name="Test")
        p.add_tag("  Backend  ")
        assert "backend" in p.tags

    def test_add_duplicate_tag_no_op(self):
        p = Project(name="Test")
        p.add_tag("backend")
        p.add_tag("backend")
        assert p.tags.count("backend") == 1

    def test_empty_tag_raises(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="cannot be empty"):
            p.add_tag("")

    def test_remove_tag(self):
        p = Project(name="Test")
        p.add_tag("backend")
        p.remove_tag("backend")
        assert "backend" not in p.tags

    def test_remove_missing_tag_raises(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="not found"):
            p.remove_tag("missing")


class TestProjectMetadata:
    def test_set_and_get(self):
        p = Project(name="Test")
        p.set_metadata("version", "1.0")
        assert p.get_metadata("version") == "1.0"

    def test_get_missing_returns_default(self):
        p = Project(name="Test")
        assert p.get_metadata("missing") is None
        assert p.get_metadata("missing", "fallback") == "fallback"

    def test_set_empty_key_raises(self):
        p = Project(name="Test")
        with pytest.raises(ValueError, match="cannot be empty"):
            p.set_metadata("", "value")


class TestProjectHelpers:
    def test_is_terminal_completed(self):
        p = Project(name="Test", status=ProjectStatus.COMPLETED)
        assert p.is_terminal()

    def test_is_terminal_archived(self):
        p = Project(name="Test", status=ProjectStatus.ARCHIVED)
        assert p.is_terminal()

    def test_not_terminal_active(self):
        p = Project(name="Test", status=ProjectStatus.ACTIVE)
        assert not p.is_terminal()

    def test_not_terminal_draft(self):
        p = Project(name="Test")
        assert not p.is_terminal()

    def test_summary(self):
        p = Project(name="Test", owner="alice")
        p.add_tag("api")
        s = p.summary()
        assert s["name"] == "Test"
        assert s["owner"] == "alice"
        assert s["status"] == "draft"
        assert "api" in s["tags"]

    def test_summary_no_tags(self):
        p = Project(name="Test")
        s = p.summary()
        assert s["tags"] == "none"
