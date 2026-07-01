"""Service layer for task operations."""

from __future__ import annotations

from typing import Optional

from workflow_service.models.activity import ActivityEntry, ActivityType
from workflow_service.models.task import Task, TaskPriority, TaskStatus


class TaskService:
    """Manages task lifecycle operations within projects."""

    def __init__(self) -> None:
        self._tasks: dict[str, Task] = {}
        self._activity_log: list[ActivityEntry] = []

    def create_task(
        self,
        title: str,
        project_id: str,
        description: str = "",
        priority: TaskPriority = TaskPriority.MEDIUM,
        assignee: Optional[str] = None,
    ) -> Task:
        """Create a new task."""
        if not title.strip():
            raise ValueError("Task title cannot be empty")
        if not project_id.strip():
            raise ValueError("Project ID cannot be empty")
        task = Task(
            title=title.strip(),
            project_id=project_id,
            description=description,
            priority=priority,
        )
        if assignee:
            task.assign(assignee)
        self._tasks[task.id] = task
        self._record_activity(
            ActivityType.TASK_CREATED,
            actor=assignee or "system",
            entity_id=task.id,
            description=f"Task '{title}' created",
            project_id=project_id,
        )
        return task

    def get_task(self, task_id: str) -> Task:
        """Get a task by ID."""
        task = self._tasks.get(task_id)
        if task is None:
            raise KeyError(f"Task '{task_id}' not found")
        return task

    def list_tasks(
        self,
        project_id: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        assignee: Optional[str] = None,
        priority: Optional[TaskPriority] = None,
        label: Optional[str] = None,
    ) -> list[Task]:
        """List tasks with optional filters."""
        results = list(self._tasks.values())
        if project_id is not None:
            results = [t for t in results if t.project_id == project_id]
        if status is not None:
            results = [t for t in results if t.status == status]
        if assignee is not None:
            results = [t for t in results if t.assignee == assignee]
        if priority is not None:
            results = [t for t in results if t.priority == priority]
        if label is not None:
            normalized = label.strip().lower()
            results = [t for t in results if normalized in t.labels]
        return sorted(results, key=lambda t: (-t.priority.value, t.created_at))

    def transition_task(self, task_id: str, action: str, actor: str = "system") -> Task:
        """Transition a task through its workflow.

        Valid actions: start, submit, approve, reject, cancel, reopen
        """
        task = self.get_task(task_id)
        old_status = task.status

        actions = {
            "start": task.start,
            "submit": task.submit_for_review,
            "approve": task.approve,
            "reject": task.reject,
            "cancel": task.cancel,
            "reopen": task.reopen,
        }
        if action not in actions:
            raise ValueError(f"Invalid action '{action}'. Valid actions: {', '.join(actions)}")
        actions[action]()

        activity_type = ActivityType.TASK_STATUS_CHANGED
        if action == "approve":
            activity_type = ActivityType.TASK_COMPLETED

        activity = self._record_activity(
            activity_type,
            actor=actor,
            entity_id=task.id,
            description=f"Task '{task.title}' {action}ed",
            project_id=task.project_id,
        )
        activity.add_change("status", old_status.value, task.status.value)
        return task

    def assign_task(self, task_id: str, assignee: str, actor: str = "system") -> Task:
        """Assign a task to a user."""
        task = self.get_task(task_id)
        old_assignee = task.assignee or "unassigned"
        task.assign(assignee)
        activity = self._record_activity(
            ActivityType.TASK_ASSIGNED,
            actor=actor,
            entity_id=task.id,
            description=f"Task '{task.title}' assigned to {assignee}",
            project_id=task.project_id,
        )
        activity.add_change("assignee", old_assignee, assignee)
        return task

    def update_task(
        self,
        task_id: str,
        title: Optional[str] = None,
        description: Optional[str] = None,
        priority: Optional[TaskPriority] = None,
    ) -> Task:
        """Update task fields."""
        task = self.get_task(task_id)
        changes: dict[str, dict[str, str]] = {}
        if title is not None:
            if not title.strip():
                raise ValueError("Task title cannot be empty")
            changes["title"] = {"old": task.title, "new": title.strip()}
            task.title = title.strip()
        if description is not None:
            changes["description"] = {"old": task.description, "new": description}
            task.description = description
        if priority is not None:
            changes["priority"] = {
                "old": task.priority.name,
                "new": priority.name,
            }
            task.priority = priority
        task._touch()
        if changes:
            activity = self._record_activity(
                ActivityType.TASK_UPDATED,
                actor="system",
                entity_id=task.id,
                description=f"Task '{task.title}' updated",
                project_id=task.project_id,
            )
            for field_name, change in changes.items():
                activity.add_change(field_name, change["old"], change["new"])
        return task

    def delete_task(self, task_id: str) -> None:
        """Delete a task."""
        task = self.get_task(task_id)
        if task.status == TaskStatus.IN_PROGRESS:
            raise ValueError("Cannot delete an in-progress task")
        del self._tasks[task_id]

    def get_project_tasks(self, project_id: str) -> list[Task]:
        """Get all tasks for a specific project."""
        return [t for t in self._tasks.values() if t.project_id == project_id]

    def get_overdue_tasks(self) -> list[Task]:
        """Get all overdue tasks."""
        return [t for t in self._tasks.values() if t.is_overdue()]

    def get_blocked_tasks(self) -> list[Task]:
        """Get all tasks that are blocked by dependencies."""
        completed_ids = [t.id for t in self._tasks.values() if t.status == TaskStatus.DONE]
        return [
            t
            for t in self._tasks.values()
            if t.is_blocked(completed_ids) and t.status == TaskStatus.TODO
        ]

    def get_task_count(self, project_id: Optional[str] = None) -> int:
        """Return total number of tasks, optionally for a specific project."""
        if project_id:
            return len([t for t in self._tasks.values() if t.project_id == project_id])
        return len(self._tasks)

    def get_tasks_by_status(self, project_id: Optional[str] = None) -> dict[str, int]:
        """Return count of tasks grouped by status."""
        tasks = self._tasks.values()
        if project_id:
            tasks = [t for t in tasks if t.project_id == project_id]
        counts: dict[str, int] = {}
        for task in tasks:
            key = task.status.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def search_tasks(self, query: str, project_id: Optional[str] = None) -> list[Task]:
        """Search tasks by title or description."""
        query_lower = query.lower().strip()
        if not query_lower:
            return []
        results = [
            t
            for t in self._tasks.values()
            if query_lower in t.title.lower() or query_lower in t.description.lower()
        ]
        if project_id:
            results = [t for t in results if t.project_id == project_id]
        return results

    def get_activity_log(
        self, project_id: Optional[str] = None, task_id: Optional[str] = None
    ) -> list[ActivityEntry]:
        """Get activity log with optional filters."""
        results = self._activity_log
        if project_id is not None:
            results = [a for a in results if a.project_id == project_id]
        if task_id is not None:
            results = [a for a in results if a.entity_id == task_id]
        return results

    def _record_activity(
        self,
        activity_type: ActivityType,
        actor: str,
        entity_id: str,
        description: str,
        project_id: Optional[str] = None,
    ) -> ActivityEntry:
        """Record an activity entry."""
        entry = ActivityEntry(
            activity_type=activity_type,
            actor=actor,
            entity_id=entity_id,
            entity_type="task",
            description=description,
            project_id=project_id,
        )
        self._activity_log.append(entry)
        return entry
