"""Tests for the TaskService."""

import pytest

from workflow_service.models.task import TaskPriority, TaskStatus
from workflow_service.services.task_service import TaskService


@pytest.fixture
def svc():
    return TaskService()


@pytest.fixture
def sample_task(svc):
    return svc.create_task("Fix bug", "proj-1", description="Fix the login bug")


class TestCreateTask:
    def test_basic_create(self, svc):
        t = svc.create_task("Fix bug", "proj-1")
        assert t.title == "Fix bug"
        assert t.project_id == "proj-1"
        assert t.status == TaskStatus.TODO

    def test_create_with_priority(self, svc):
        t = svc.create_task("Fix bug", "proj-1", priority=TaskPriority.HIGH)
        assert t.priority == TaskPriority.HIGH

    def test_create_with_assignee(self, svc):
        t = svc.create_task("Fix bug", "proj-1", assignee="alice")
        assert t.assignee == "alice"

    def test_empty_title_raises(self, svc):
        with pytest.raises(ValueError, match="title cannot be empty"):
            svc.create_task("", "proj-1")

    def test_empty_project_id_raises(self, svc):
        with pytest.raises(ValueError, match="Project ID cannot be empty"):
            svc.create_task("Fix bug", "")

    def test_create_records_activity(self, svc, sample_task):
        log = svc.get_activity_log(task_id=sample_task.id)
        assert len(log) == 1


class TestGetTask:
    def test_get_existing(self, svc, sample_task):
        fetched = svc.get_task(sample_task.id)
        assert fetched.title == "Fix bug"

    def test_get_missing_raises(self, svc):
        with pytest.raises(KeyError, match="not found"):
            svc.get_task("nonexistent")


class TestListTasks:
    def test_list_all(self, svc):
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-1")
        assert len(svc.list_tasks()) == 2

    def test_filter_by_project(self, svc):
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-2")
        result = svc.list_tasks(project_id="proj-1")
        assert len(result) == 1

    def test_filter_by_status(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        result = svc.list_tasks(status=TaskStatus.IN_PROGRESS)
        assert len(result) == 1

    def test_filter_by_assignee(self, svc):
        svc.create_task("A", "proj-1", assignee="alice")
        svc.create_task("B", "proj-1", assignee="bob")
        result = svc.list_tasks(assignee="alice")
        assert len(result) == 1

    def test_filter_by_priority(self, svc):
        svc.create_task("A", "proj-1", priority=TaskPriority.HIGH)
        svc.create_task("B", "proj-1", priority=TaskPriority.LOW)
        result = svc.list_tasks(priority=TaskPriority.HIGH)
        assert len(result) == 1

    def test_filter_by_label(self, svc, sample_task):
        sample_task.add_label("urgent")
        result = svc.list_tasks(label="urgent")
        assert len(result) == 1

    def test_sorted_by_priority_desc(self, svc):
        svc.create_task("Low", "proj-1", priority=TaskPriority.LOW)
        svc.create_task("High", "proj-1", priority=TaskPriority.HIGH)
        result = svc.list_tasks()
        assert result[0].priority == TaskPriority.HIGH


class TestTransitionTask:
    def test_start(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        assert sample_task.status == TaskStatus.IN_PROGRESS

    def test_submit(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        svc.transition_task(sample_task.id, "submit")
        assert sample_task.status == TaskStatus.IN_REVIEW

    def test_approve(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        svc.transition_task(sample_task.id, "submit")
        svc.transition_task(sample_task.id, "approve")
        assert sample_task.status == TaskStatus.DONE

    def test_reject(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        svc.transition_task(sample_task.id, "submit")
        svc.transition_task(sample_task.id, "reject")
        assert sample_task.status == TaskStatus.IN_PROGRESS

    def test_cancel(self, svc, sample_task):
        svc.transition_task(sample_task.id, "cancel")
        assert sample_task.status == TaskStatus.CANCELLED

    def test_reopen(self, svc, sample_task):
        svc.transition_task(sample_task.id, "cancel")
        svc.transition_task(sample_task.id, "reopen")
        assert sample_task.status == TaskStatus.TODO

    def test_invalid_action_raises(self, svc, sample_task):
        with pytest.raises(ValueError, match="Invalid action"):
            svc.transition_task(sample_task.id, "explode")

    def test_transition_records_activity(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start", actor="alice")
        log = svc.get_activity_log(task_id=sample_task.id)
        assert len(log) == 2


class TestAssignTask:
    def test_assign(self, svc, sample_task):
        svc.assign_task(sample_task.id, "alice")
        assert sample_task.assignee == "alice"

    def test_assign_records_activity(self, svc, sample_task):
        svc.assign_task(sample_task.id, "alice", actor="bob")
        log = svc.get_activity_log(task_id=sample_task.id)
        assert any("assigned" in a.description for a in log)


class TestUpdateTask:
    def test_update_title(self, svc, sample_task):
        svc.update_task(sample_task.id, title="Fix critical bug")
        assert sample_task.title == "Fix critical bug"

    def test_update_description(self, svc, sample_task):
        svc.update_task(sample_task.id, description="Updated desc")
        assert sample_task.description == "Updated desc"

    def test_update_priority(self, svc, sample_task):
        svc.update_task(sample_task.id, priority=TaskPriority.CRITICAL)
        assert sample_task.priority == TaskPriority.CRITICAL

    def test_empty_title_raises(self, svc, sample_task):
        with pytest.raises(ValueError, match="title cannot be empty"):
            svc.update_task(sample_task.id, title="")

    def test_update_records_activity(self, svc, sample_task):
        svc.update_task(sample_task.id, title="New Title")
        log = svc.get_activity_log(task_id=sample_task.id)
        assert any("updated" in a.description for a in log)


class TestDeleteTask:
    def test_delete_todo(self, svc, sample_task):
        svc.delete_task(sample_task.id)
        with pytest.raises(KeyError):
            svc.get_task(sample_task.id)

    def test_delete_in_progress_raises(self, svc, sample_task):
        svc.transition_task(sample_task.id, "start")
        with pytest.raises(ValueError, match="Cannot delete an in-progress"):
            svc.delete_task(sample_task.id)


class TestTaskQueries:
    def test_get_project_tasks(self, svc):
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-1")
        svc.create_task("C", "proj-2")
        result = svc.get_project_tasks("proj-1")
        assert len(result) == 2

    def test_get_task_count(self, svc):
        assert svc.get_task_count() == 0
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-2")
        assert svc.get_task_count() == 2
        assert svc.get_task_count(project_id="proj-1") == 1

    def test_get_tasks_by_status(self, svc, sample_task):
        svc.create_task("B", "proj-1")
        stats = svc.get_tasks_by_status()
        assert stats["todo"] == 2

    def test_get_tasks_by_status_with_project(self, svc):
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-2")
        stats = svc.get_tasks_by_status(project_id="proj-1")
        assert stats["todo"] == 1

    def test_search_tasks(self, svc):
        svc.create_task("Fix login bug", "proj-1", description="auth issue")
        svc.create_task("Add feature", "proj-1")
        results = svc.search_tasks("login")
        assert len(results) == 1

    def test_search_by_description(self, svc):
        svc.create_task("Fix bug", "proj-1", description="auth issue")
        results = svc.search_tasks("auth")
        assert len(results) == 1

    def test_search_with_project_filter(self, svc):
        svc.create_task("Fix bug", "proj-1")
        svc.create_task("Fix bug", "proj-2")
        results = svc.search_tasks("fix", project_id="proj-1")
        assert len(results) == 1

    def test_search_empty_query(self, svc):
        svc.create_task("Fix bug", "proj-1")
        assert svc.search_tasks("") == []

    def test_get_blocked_tasks(self, svc):
        t1 = svc.create_task("A", "proj-1")
        t2 = svc.create_task("B", "proj-1")
        t2.add_dependency(t1.id)
        blocked = svc.get_blocked_tasks()
        assert len(blocked) == 1
        assert blocked[0].id == t2.id

    def test_get_overdue_tasks(self, svc):
        from datetime import datetime, timezone

        t = svc.create_task("Overdue", "proj-1")
        t.due_date = datetime(2020, 1, 1, tzinfo=timezone.utc)
        overdue = svc.get_overdue_tasks()
        assert len(overdue) == 1

    def test_get_activity_log_by_project(self, svc):
        svc.create_task("A", "proj-1")
        svc.create_task("B", "proj-2")
        log = svc.get_activity_log(project_id="proj-1")
        assert len(log) == 1
        assert all(a.project_id == "proj-1" for a in log)
