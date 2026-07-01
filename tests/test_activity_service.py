"""Tests for the ActivityService."""

from datetime import datetime, timezone

import pytest

from workflow_service.models.activity import ActivityType
from workflow_service.services.activity_service import ActivityService


@pytest.fixture
def svc():
    return ActivityService()


@pytest.fixture
def populated_svc(svc):
    svc.record(
        ActivityType.PROJECT_CREATED,
        actor="alice",
        entity_id="proj-1",
        entity_type="project",
        description="Created Project Alpha",
        project_id="proj-1",
    )
    svc.record(
        ActivityType.TASK_CREATED,
        actor="bob",
        entity_id="task-1",
        entity_type="task",
        description="Created task Fix Bug",
        project_id="proj-1",
    )
    svc.record(
        ActivityType.TASK_ASSIGNED,
        actor="alice",
        entity_id="task-1",
        entity_type="task",
        description="Assigned task to bob",
        project_id="proj-1",
        changes={"assignee": {"old": "unassigned", "new": "bob"}},
    )
    svc.record(
        ActivityType.PROJECT_CREATED,
        actor="charlie",
        entity_id="proj-2",
        entity_type="project",
        description="Created Project Beta",
        project_id="proj-2",
    )
    return svc


class TestRecord:
    def test_basic_record(self, svc):
        entry = svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created project",
        )
        assert entry.actor == "alice"
        assert entry.activity_type == ActivityType.PROJECT_CREATED
        assert svc.total_entries == 1

    def test_record_with_changes(self, svc):
        entry = svc.record(
            ActivityType.TASK_STATUS_CHANGED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Status changed",
            changes={"status": {"old": "todo", "new": "in_progress"}},
        )
        assert entry.has_changes()
        assert "status" in entry.get_changed_fields()

    def test_record_with_metadata(self, svc):
        entry = svc.record(
            ActivityType.COMMENT_ADDED,
            actor="alice",
            entity_id="task-1",
            entity_type="task",
            description="Comment added",
            metadata={"source": "web"},
        )
        assert entry.get_metadata("source") == "web"

    def test_record_with_project_id(self, svc):
        entry = svc.record(
            ActivityType.TASK_CREATED,
            actor="bob",
            entity_id="task-1",
            entity_type="task",
            description="Created task",
            project_id="proj-1",
        )
        assert entry.project_id == "proj-1"

    def test_empty_actor_raises(self, svc):
        with pytest.raises(ValueError, match="Actor cannot be empty"):
            svc.record(
                ActivityType.PROJECT_CREATED,
                actor="",
                entity_id="proj-1",
                entity_type="project",
                description="Created",
            )

    def test_empty_entity_id_raises(self, svc):
        with pytest.raises(ValueError, match="Entity ID cannot be empty"):
            svc.record(
                ActivityType.PROJECT_CREATED,
                actor="alice",
                entity_id="",
                entity_type="project",
                description="Created",
            )

    def test_empty_description_raises(self, svc):
        with pytest.raises(ValueError, match="Description cannot be empty"):
            svc.record(
                ActivityType.PROJECT_CREATED,
                actor="alice",
                entity_id="proj-1",
                entity_type="project",
                description="",
            )


class TestGetFeed:
    def test_default_feed(self, populated_svc):
        feed = populated_svc.get_feed()
        assert len(feed) == 4

    def test_filter_by_project(self, populated_svc):
        feed = populated_svc.get_feed(project_id="proj-1")
        assert len(feed) == 3

    def test_filter_by_actor(self, populated_svc):
        feed = populated_svc.get_feed(actor="alice")
        assert len(feed) == 2

    def test_filter_by_type(self, populated_svc):
        feed = populated_svc.get_feed(activity_type=ActivityType.PROJECT_CREATED)
        assert len(feed) == 2

    def test_filter_by_entity_type(self, populated_svc):
        feed = populated_svc.get_feed(entity_type="task")
        assert len(feed) == 2

    def test_pagination(self, populated_svc):
        feed = populated_svc.get_feed(limit=2, offset=0)
        assert len(feed) == 2
        feed2 = populated_svc.get_feed(limit=2, offset=2)
        assert len(feed2) == 2

    def test_sorted_newest_first(self, populated_svc):
        feed = populated_svc.get_feed()
        for i in range(len(feed) - 1):
            assert feed[i].timestamp >= feed[i + 1].timestamp

    def test_filter_by_since(self, svc):
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="p1",
            entity_type="project",
            description="Old entry",
        )
        cutoff = datetime.now(timezone.utc)
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="p2",
            entity_type="project",
            description="New entry",
        )
        feed = svc.get_feed(since=cutoff)
        assert len(feed) == 1
        assert feed[0].entity_id == "p2"

    def test_filter_by_until(self, svc):
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="p1",
            entity_type="project",
            description="First",
        )
        cutoff = datetime.now(timezone.utc)
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="p2",
            entity_type="project",
            description="Second",
        )
        feed = svc.get_feed(until=cutoff)
        assert len(feed) >= 1
        assert all(e.timestamp <= cutoff for e in feed)


class TestGetEntry:
    def test_get_existing(self, svc):
        entry = svc.record(
            ActivityType.PROJECT_CREATED,
            actor="alice",
            entity_id="proj-1",
            entity_type="project",
            description="Created",
        )
        found = svc.get_entry(entry.id)
        assert found.id == entry.id

    def test_get_missing_raises(self, svc):
        with pytest.raises(KeyError, match="not found"):
            svc.get_entry("nonexistent")


class TestEntityHistory:
    def test_history(self, populated_svc):
        history = populated_svc.get_entity_history("task-1")
        assert len(history) == 2

    def test_history_with_type(self, populated_svc):
        history = populated_svc.get_entity_history("task-1", entity_type="task")
        assert len(history) == 2

    def test_history_sorted_chronologically(self, populated_svc):
        history = populated_svc.get_entity_history("task-1")
        for i in range(len(history) - 1):
            assert history[i].timestamp <= history[i + 1].timestamp


class TestActorActivity:
    def test_actor_activity(self, populated_svc):
        activity = populated_svc.get_actor_activity("alice")
        assert len(activity) == 2
        assert all(a.actor == "alice" for a in activity)

    def test_actor_activity_with_limit(self, populated_svc):
        activity = populated_svc.get_actor_activity("alice", limit=1)
        assert len(activity) == 1


class TestProjectTimeline:
    def test_timeline(self, populated_svc):
        timeline = populated_svc.get_project_timeline("proj-1")
        assert len(timeline) == 3
        for i in range(len(timeline) - 1):
            assert timeline[i].timestamp <= timeline[i + 1].timestamp


class TestCountActivities:
    def test_count_all(self, populated_svc):
        assert populated_svc.count_activities() == 4

    def test_count_by_project(self, populated_svc):
        assert populated_svc.count_activities(project_id="proj-1") == 3

    def test_count_by_type(self, populated_svc):
        count = populated_svc.count_activities(activity_type=ActivityType.PROJECT_CREATED)
        assert count == 2

    def test_count_with_since(self, svc):
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="a",
            entity_id="p1",
            entity_type="project",
            description="Old",
        )
        cutoff = datetime.now(timezone.utc)
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="a",
            entity_id="p2",
            entity_type="project",
            description="New",
        )
        assert svc.count_activities(since=cutoff) == 1


class TestActivitySummary:
    def test_summary(self, populated_svc):
        summary = populated_svc.get_activity_summary()
        assert summary["project_created"] == 2
        assert summary["task_created"] == 1
        assert summary["task_assigned"] == 1

    def test_summary_by_project(self, populated_svc):
        summary = populated_svc.get_activity_summary(project_id="proj-2")
        assert summary["project_created"] == 1
        assert len(summary) == 1


class TestRecentActors:
    def test_recent_actors(self, populated_svc):
        actors = populated_svc.get_recent_actors()
        assert "charlie" in actors
        assert "alice" in actors
        assert "bob" in actors

    def test_recent_actors_limit(self, populated_svc):
        actors = populated_svc.get_recent_actors(limit=1)
        assert len(actors) == 1


class TestClearBefore:
    def test_clear_removes_old(self, svc):
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="a",
            entity_id="p1",
            entity_type="project",
            description="Old",
        )
        cutoff = datetime.now(timezone.utc)
        svc.record(
            ActivityType.PROJECT_CREATED,
            actor="a",
            entity_id="p2",
            entity_type="project",
            description="New",
        )
        removed = svc.clear_before(cutoff)
        assert removed == 1
        assert svc.total_entries == 1


class TestExportFeed:
    def test_export(self, populated_svc):
        exported = populated_svc.export_feed()
        assert len(exported) == 4
        assert all(isinstance(e, dict) for e in exported)

    def test_export_by_project(self, populated_svc):
        exported = populated_svc.export_feed(project_id="proj-1")
        assert len(exported) == 3
