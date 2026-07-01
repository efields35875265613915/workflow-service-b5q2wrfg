"""Task endpoints.

Error handling approach:
- Cross-entity validation (project_id existence) is enforced in the service layer
  and errors propagate cleanly.
- State-transition violations produce ValidationError with allowed transitions.
"""

from __future__ import annotations

from fastapi import APIRouter, Query, status

from app.models import Task, TaskCreate, TaskUpdate
from app.services import TaskService

router = APIRouter(prefix="/tasks", tags=["tasks"])

_service = TaskService()


@router.get("", response_model=list[Task])
def list_tasks(project_id: str | None = Query(default=None)) -> list[Task]:
    # If project_id is provided but invalid, NotFoundError propagates
    return _service.list_tasks(project_id=project_id)


@router.get("/{task_id}", response_model=Task)
def get_task(task_id: str) -> Task:
    return _service.get_task(task_id)


@router.post("", response_model=Task, status_code=status.HTTP_201_CREATED)
def create_task(data: TaskCreate) -> Task:
    # NotFoundError propagates if project_id doesn't exist
    return _service.create_task(data)


@router.patch("/{task_id}", response_model=Task)
def update_task(task_id: str, data: TaskUpdate) -> Task:
    # NotFoundError, ValidationError (bad transition) propagate
    return _service.update_task(task_id, data)


@router.delete("/{task_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_task(task_id: str) -> None:
    _service.delete_task(task_id)
