"""Project endpoints.

Error handling approach:
- Service-layer exceptions propagate directly — no try/except wrapping that
  would swallow or transform errors.
- FastAPI + middleware handle the conversion to HTTP responses.
- Explicit status codes on success paths (201 for creation, 204 for deletion).
"""

from __future__ import annotations

from fastapi import APIRouter, status

from app.models import Project, ProjectCreate, ProjectUpdate
from app.services import ProjectService

router = APIRouter(prefix="/projects", tags=["projects"])

_service = ProjectService()


@router.get("", response_model=list[Project])
def list_projects() -> list[Project]:
    return _service.list_projects()


@router.get("/{project_id}", response_model=Project)
def get_project(project_id: str) -> Project:
    # NotFoundError propagates to middleware — never returns None to client
    return _service.get_project(project_id)


@router.post("", response_model=Project, status_code=status.HTTP_201_CREATED)
def create_project(data: ProjectCreate) -> Project:
    # ConflictError propagates if name is duplicate
    return _service.create_project(data)


@router.patch("/{project_id}", response_model=Project)
def update_project(project_id: str, data: ProjectUpdate) -> Project:
    # NotFoundError or ValidationError propagates
    return _service.update_project(project_id, data)


@router.delete("/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_project(project_id: str) -> None:
    # NotFoundError propagates — doesn't silently succeed for missing resources
    _service.delete_project(project_id)
