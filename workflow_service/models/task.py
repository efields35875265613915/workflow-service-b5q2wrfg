"""Task model for the workflow service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class TaskStatus(Enum):
    """Status of a task."""

    TODO = "todo"
    IN_PROGRESS = "in_progress"
    IN_REVIEW = "in_review"
    DONE = "done"
    CANCELLED = "cancelled"


class TaskPriority(Enum):
    """Priority level of a task."""

    LOW = 1
    MEDIUM = 2
    HIGH = 3
    CRITICAL = 4


@dataclass
class Task:
    """Represents a task within a project."""

    title: str
    project_id: str
    description: str = ""
    status: TaskStatus = TaskStatus.TODO
    priority: TaskPriority = TaskPriority.MEDIUM
    assignee: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    due_date: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    labels: list[str] = field(default_factory=list)
    depends_on: list[str] = field(default_factory=list)

    def start(self) -> None:
        """Start working on the task."""
        if self.status != TaskStatus.TODO:
            raise ValueError("Can only start tasks with TODO status")
        self.status = TaskStatus.IN_PROGRESS
        self._touch()

    def submit_for_review(self) -> None:
        """Submit the task for review."""
        if self.status != TaskStatus.IN_PROGRESS:
            raise ValueError("Can only submit in-progress tasks for review")
        self.status = TaskStatus.IN_REVIEW
        self._touch()

    def approve(self) -> None:
        """Approve and mark the task as done."""
        if self.status != TaskStatus.IN_REVIEW:
            raise ValueError("Can only approve tasks that are in review")
        self.status = TaskStatus.DONE
        self.completed_at = datetime.now(timezone.utc)
        self._touch()

    def reject(self) -> None:
        """Reject the task back to in-progress."""
        if self.status != TaskStatus.IN_REVIEW:
            raise ValueError("Can only reject tasks that are in review")
        self.status = TaskStatus.IN_PROGRESS
        self._touch()

    def cancel(self) -> None:
        """Cancel the task."""
        if self.status == TaskStatus.DONE:
            raise ValueError("Cannot cancel a completed task")
        if self.status == TaskStatus.CANCELLED:
            raise ValueError("Task is already cancelled")
        self.status = TaskStatus.CANCELLED
        self._touch()

    def reopen(self) -> None:
        """Reopen a cancelled task."""
        if self.status != TaskStatus.CANCELLED:
            raise ValueError("Can only reopen cancelled tasks")
        self.status = TaskStatus.TODO
        self.completed_at = None
        self._touch()

    def assign(self, assignee: str) -> None:
        """Assign the task to a user."""
        if not assignee.strip():
            raise ValueError("Assignee cannot be empty")
        self.assignee = assignee.strip()
        self._touch()

    def unassign(self) -> None:
        """Remove the assignee from the task."""
        self.assignee = None
        self._touch()

    def set_due_date(self, due_date: datetime) -> None:
        """Set the due date for the task."""
        if due_date < self.created_at:
            raise ValueError("Due date cannot be before the creation date")
        self.due_date = due_date
        self._touch()

    def clear_due_date(self) -> None:
        """Remove the due date."""
        self.due_date = None
        self._touch()

    def add_label(self, label: str) -> None:
        """Add a label to the task."""
        normalized = label.strip().lower()
        if not normalized:
            raise ValueError("Label cannot be empty")
        if normalized not in self.labels:
            self.labels.append(normalized)
            self._touch()

    def remove_label(self, label: str) -> None:
        """Remove a label from the task."""
        normalized = label.strip().lower()
        if normalized not in self.labels:
            raise ValueError(f"Label '{normalized}' not found")
        self.labels.remove(normalized)
        self._touch()

    def add_dependency(self, task_id: str) -> None:
        """Add a dependency on another task."""
        if task_id == self.id:
            raise ValueError("A task cannot depend on itself")
        if task_id in self.depends_on:
            return
        self.depends_on.append(task_id)
        self._touch()

    def remove_dependency(self, task_id: str) -> None:
        """Remove a dependency."""
        if task_id not in self.depends_on:
            raise ValueError(f"Dependency '{task_id}' not found")
        self.depends_on.remove(task_id)
        self._touch()

    def is_overdue(self) -> bool:
        """Check if the task is past its due date."""
        if self.due_date is None:
            return False
        if self.status in (TaskStatus.DONE, TaskStatus.CANCELLED):
            return False
        return datetime.now(timezone.utc) > self.due_date

    def is_blocked(self, completed_task_ids: list[str]) -> bool:
        """Check if the task is blocked by incomplete dependencies."""
        if not self.depends_on:
            return False
        return not all(dep in completed_task_ids for dep in self.depends_on)

    def summary(self) -> dict[str, str]:
        """Return a summary dict of the task."""
        return {
            "id": self.id,
            "title": self.title,
            "project_id": self.project_id,
            "status": self.status.value,
            "priority": self.priority.name.lower(),
            "assignee": self.assignee or "unassigned",
            "due_date": self.due_date.isoformat() if self.due_date else "none",
        }

    def _touch(self) -> None:
        """Update the updated_at timestamp."""
        self.updated_at = datetime.now(timezone.utc)
