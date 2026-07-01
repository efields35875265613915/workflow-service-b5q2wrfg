"""Task service with proper error propagation.

Key error-handling patterns:
- State-transition validation raises ValidationError with context.
- Cross-entity references (project_id) are validated — not silently accepted.
- Every code path either returns a value or raises; no implicit None returns.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from app.exceptions import NotFoundError, ValidationError
from app.models import Task, TaskCreate, TaskStatus, TaskUpdate
from app.services.project_service import ProjectService

logger = logging.getLogger(__name__)

# In-memory store
_tasks: dict[str, Task] = {}

# Valid state transitions
_VALID_TRANSITIONS: dict[TaskStatus, set[TaskStatus]] = {
    TaskStatus.PENDING: {TaskStatus.IN_PROGRESS, TaskStatus.CANCELLED},
    TaskStatus.IN_PROGRESS: {TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.PENDING},
    TaskStatus.COMPLETED: set(),
    TaskStatus.CANCELLED: {TaskStatus.PENDING},
}


class TaskService:
    def __init__(self) -> None:
        self._project_service = ProjectService()

    def list_tasks(self, project_id: str | None = None) -> list[Task]:
        if project_id is not None:
            # Validate project exists — don't silently return empty list for bad ID
            self._project_service.get_project(project_id)
            return [t for t in _tasks.values() if t.project_id == project_id]
        return list(_tasks.values())

    def get_task(self, task_id: str) -> Task:
        task = _tasks.get(task_id)
        if task is None:
            logger.warning("Task lookup failed", extra={"task_id": task_id})
            raise NotFoundError("Task", task_id)
        return task

    def create_task(self, data: TaskCreate) -> Task:
        # Validate the referenced project exists — propagate NotFoundError
        self._project_service.get_project(data.project_id)

        now = datetime.now(UTC)
        task = Task(
            id=str(uuid.uuid4()),
            title=data.title,
            description=data.description,
            status=TaskStatus.PENDING,
            project_id=data.project_id,
            assignee=data.assignee,
            created_at=now,
            updated_at=now,
        )
        _tasks[task.id] = task
        logger.info("Task created", extra={"task_id": task.id, "project_id": data.project_id})
        return task

    def update_task(self, task_id: str, data: TaskUpdate) -> Task:
        task = self.get_task(task_id)  # Propagates NotFoundError

        update_fields = data.model_dump(exclude_unset=True)
        if not update_fields:
            raise ValidationError(
                "At least one field must be provided for update",
                details={"provided_fields": []},
            )

        # Validate state transition if status is being changed
        if data.status is not None and data.status != task.status:
            self._validate_transition(task.status, data.status)

        updated = task.model_copy(update={**update_fields, "updated_at": datetime.now(UTC)})
        _tasks[task_id] = updated
        logger.info(
            "Task updated",
            extra={"task_id": task_id, "fields": list(update_fields)},
        )
        return updated

    def delete_task(self, task_id: str) -> None:
        if task_id not in _tasks:
            raise NotFoundError("Task", task_id)
        del _tasks[task_id]
        logger.info("Task deleted", extra={"task_id": task_id})

    def _validate_transition(self, current: TaskStatus, target: TaskStatus) -> None:
        allowed = _VALID_TRANSITIONS.get(current, set())
        if target not in allowed:
            raise ValidationError(
                f"Cannot transition task from '{current}' to '{target}'",
                details={
                    "current_status": current,
                    "target_status": target,
                    "allowed_transitions": sorted(allowed),
                },
            )
