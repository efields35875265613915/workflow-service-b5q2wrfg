"""Tests for the Task model."""

from datetime import datetime, timedelta, timezone

import pytest

from workflow_service.models.task import Task, TaskPriority, TaskStatus


class TestTaskCreation:
    def test_default_status_is_todo(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert t.status == TaskStatus.TODO

    def test_title_is_set(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert t.title == "Fix bug"

    def test_default_priority(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert t.priority == TaskPriority.MEDIUM

    def test_default_no_assignee(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert t.assignee is None


class TestTaskStart:
    def test_start(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.start()
        assert t.status == TaskStatus.IN_PROGRESS

    def test_cannot_start_non_todo(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.IN_PROGRESS)
        with pytest.raises(ValueError, match="TODO status"):
            t.start()


class TestTaskSubmitForReview:
    def test_submit(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.IN_PROGRESS)
        t.submit_for_review()
        assert t.status == TaskStatus.IN_REVIEW

    def test_cannot_submit_non_in_progress(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="in-progress"):
            t.submit_for_review()


class TestTaskApprove:
    def test_approve(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.IN_REVIEW)
        t.approve()
        assert t.status == TaskStatus.DONE
        assert t.completed_at is not None

    def test_cannot_approve_non_review(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="in review"):
            t.approve()


class TestTaskReject:
    def test_reject(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.IN_REVIEW)
        t.reject()
        assert t.status == TaskStatus.IN_PROGRESS

    def test_cannot_reject_non_review(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="in review"):
            t.reject()


class TestTaskCancel:
    def test_cancel(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.cancel()
        assert t.status == TaskStatus.CANCELLED

    def test_cannot_cancel_done(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.DONE)
        with pytest.raises(ValueError, match="Cannot cancel a completed"):
            t.cancel()

    def test_cannot_cancel_already_cancelled(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.CANCELLED)
        with pytest.raises(ValueError, match="already cancelled"):
            t.cancel()


class TestTaskReopen:
    def test_reopen(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.CANCELLED)
        t.reopen()
        assert t.status == TaskStatus.TODO
        assert t.completed_at is None

    def test_cannot_reopen_non_cancelled(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="cancelled tasks"):
            t.reopen()


class TestTaskAssignment:
    def test_assign(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.assign("alice")
        assert t.assignee == "alice"

    def test_assign_strips_whitespace(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.assign("  alice  ")
        assert t.assignee == "alice"

    def test_assign_empty_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="cannot be empty"):
            t.assign("")

    def test_unassign(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.assign("alice")
        t.unassign()
        assert t.assignee is None


class TestTaskDueDate:
    def test_set_due_date(self):
        t = Task(title="Fix bug", project_id="proj-1")
        future = datetime.now(timezone.utc) + timedelta(days=7)
        t.set_due_date(future)
        assert t.due_date == future

    def test_set_due_date_before_creation_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        past = t.created_at - timedelta(days=1)
        with pytest.raises(ValueError, match="before the creation date"):
            t.set_due_date(past)

    def test_clear_due_date(self):
        t = Task(title="Fix bug", project_id="proj-1")
        future = datetime.now(timezone.utc) + timedelta(days=7)
        t.set_due_date(future)
        t.clear_due_date()
        assert t.due_date is None


class TestTaskLabels:
    def test_add_label(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_label("urgent")
        assert "urgent" in t.labels

    def test_add_duplicate_no_op(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_label("urgent")
        t.add_label("urgent")
        assert t.labels.count("urgent") == 1

    def test_add_empty_label_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="cannot be empty"):
            t.add_label("")

    def test_remove_label(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_label("urgent")
        t.remove_label("urgent")
        assert "urgent" not in t.labels

    def test_remove_missing_label_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="not found"):
            t.remove_label("missing")


class TestTaskDependencies:
    def test_add_dependency(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_dependency("task-2")
        assert "task-2" in t.depends_on

    def test_add_self_dependency_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="cannot depend on itself"):
            t.add_dependency(t.id)

    def test_add_duplicate_dependency_no_op(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_dependency("task-2")
        t.add_dependency("task-2")
        assert t.depends_on.count("task-2") == 1

    def test_remove_dependency(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_dependency("task-2")
        t.remove_dependency("task-2")
        assert "task-2" not in t.depends_on

    def test_remove_missing_dependency_raises(self):
        t = Task(title="Fix bug", project_id="proj-1")
        with pytest.raises(ValueError, match="not found"):
            t.remove_dependency("task-99")


class TestTaskOverdue:
    def test_not_overdue_without_due_date(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert not t.is_overdue()

    def test_overdue_past_due(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.due_date = datetime(2020, 1, 1, tzinfo=timezone.utc)
        assert t.is_overdue()

    def test_not_overdue_if_done(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.DONE)
        t.due_date = datetime(2020, 1, 1, tzinfo=timezone.utc)
        assert not t.is_overdue()

    def test_not_overdue_if_cancelled(self):
        t = Task(title="Fix bug", project_id="proj-1", status=TaskStatus.CANCELLED)
        t.due_date = datetime(2020, 1, 1, tzinfo=timezone.utc)
        assert not t.is_overdue()

    def test_not_overdue_future(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.due_date = datetime.now(timezone.utc) + timedelta(days=30)
        assert not t.is_overdue()


class TestTaskBlocked:
    def test_not_blocked_without_deps(self):
        t = Task(title="Fix bug", project_id="proj-1")
        assert not t.is_blocked([])

    def test_blocked_by_incomplete(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_dependency("task-2")
        assert t.is_blocked([])

    def test_not_blocked_when_deps_complete(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.add_dependency("task-2")
        assert not t.is_blocked(["task-2"])


class TestTaskSummary:
    def test_summary_basic(self):
        t = Task(title="Fix bug", project_id="proj-1")
        s = t.summary()
        assert s["title"] == "Fix bug"
        assert s["status"] == "todo"
        assert s["priority"] == "medium"
        assert s["assignee"] == "unassigned"
        assert s["due_date"] == "none"

    def test_summary_with_assignee_and_due(self):
        t = Task(title="Fix bug", project_id="proj-1")
        t.assign("alice")
        due = datetime(2025, 6, 15, tzinfo=timezone.utc)
        t.due_date = due
        s = t.summary()
        assert s["assignee"] == "alice"
        assert "2025" in s["due_date"]
