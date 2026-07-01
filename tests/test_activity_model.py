"""Tests for the ActivityEntry model."""

import pytest

from workflow_service.models.activity import ActivityEntry, ActivityType


class TestActivityEntry:
    def test_creation(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created project",
        )
        assert entry.actor == "alice"
        assert entry.activity_type == ActivityType.PROJECT_CREATED

    def test_add_change(self):
        entry = ActivityEntry(
            activity_type=ActivityType.TASK_STATUS_CHANGED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Status changed",
        )
        entry.add_change("status", "todo", "in_progress")
        assert entry.has_changes()
        assert "status" in entry.get_changed_fields()

    def test_set_metadata(self):
        entry = ActivityEntry(
            activity_type=ActivityType.COMMENT_ADDED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Comment",
        )
        entry.set_metadata("source", "web")
        assert entry.get_metadata("source") == "web"

    def test_set_metadata_empty_key_raises(self):
        entry = ActivityEntry(
            activity_type=ActivityType.COMMENT_ADDED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Comment",
        )
        with pytest.raises(ValueError, match="cannot be empty"):
            entry.set_metadata("", "value")

    def test_get_metadata_default(self):
        entry = ActivityEntry(
            activity_type=ActivityType.COMMENT_ADDED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Comment",
        )
        assert entry.get_metadata("missing") is None
        assert entry.get_metadata("missing", "default") == "default"

    def test_has_changes_false(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        assert not entry.has_changes()

    def test_get_changed_fields_empty(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        assert entry.get_changed_fields() == []

    def test_format_changes(self):
        entry = ActivityEntry(
            activity_type=ActivityType.TASK_STATUS_CHANGED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Changed",
        )
        entry.add_change("status", "todo", "done")
        entry.add_change("assignee", "alice", "bob")
        formatted = entry.format_changes()
        assert "status:" in formatted
        assert "'todo' -> 'done'" in formatted
        assert "assignee:" in formatted

    def test_format_changes_empty(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        assert entry.format_changes() == "No changes recorded"

    def test_is_project_activity(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        assert entry.is_project_activity()
        assert not entry.is_task_activity()

    def test_is_task_activity(self):
        entry = ActivityEntry(
            activity_type=ActivityType.TASK_CREATED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Created",
        )
        assert entry.is_task_activity()
        assert not entry.is_project_activity()

    def test_all_project_activity_types(self):
        for at in [
            ActivityType.PROJECT_CREATED,
            ActivityType.PROJECT_UPDATED,
            ActivityType.PROJECT_STATUS_CHANGED,
            ActivityType.PROJECT_ARCHIVED,
        ]:
            entry = ActivityEntry(
                activity_type=at,
                actor="a",
                entity_id="p1",
                entity_type="project",
                description="d",
            )
            assert entry.is_project_activity()

    def test_all_task_activity_types(self):
        for at in [
            ActivityType.TASK_CREATED,
            ActivityType.TASK_UPDATED,
            ActivityType.TASK_STATUS_CHANGED,
            ActivityType.TASK_ASSIGNED,
            ActivityType.TASK_COMPLETED,
        ]:
            entry = ActivityEntry(
                activity_type=at,
                actor="a",
                entity_id="t1",
                entity_type="task",
                description="d",
            )
            assert entry.is_task_activity()

    def test_comment_is_neither(self):
        entry = ActivityEntry(
            activity_type=ActivityType.COMMENT_ADDED,
            actor="a",
            entity_id="t1",
            entity_type="task",
            description="d",
        )
        assert not entry.is_project_activity()
        assert not entry.is_task_activity()

    def test_summary(self):
        entry = ActivityEntry(
            activity_type=ActivityType.TASK_CREATED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Created task",
            project_id="proj-1",
        )
        s = entry.summary()
        assert s["actor"] == "alice"
        assert s["type"] == "task_created"
        assert "task:task-1" in s["entity"]

    def test_age_seconds(self):
        entry = ActivityEntry(
            activity_type=ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        age = entry.age_seconds()
        assert age >= 0
        assert age < 5
