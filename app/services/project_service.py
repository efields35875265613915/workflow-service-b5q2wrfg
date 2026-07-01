"""Project service with explicit error propagation.

Key error-handling patterns demonstrated:
- Raise domain exceptions instead of returning None or empty results silently.
- Log errors with structured context before raising.
- Never catch-and-ignore; always re-raise or wrap in a domain exception.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from app.exceptions import ConflictError, NotFoundError, ValidationError
from app.models import Project, ProjectCreate, ProjectUpdate

logger = logging.getLogger(__name__)

# In-memory store for prototype
_projects: dict[str, Project] = {}


class ProjectService:
    def list_projects(self) -> list[Project]:
        return list(_projects.values())

    def get_project(self, project_id: str) -> Project:
        project = _projects.get(project_id)
        if project is None:
            logger.warning("Project lookup failed", extra={"project_id": project_id})
            raise NotFoundError("Project", project_id)
        return project

    def create_project(self, data: ProjectCreate) -> Project:
        # Check for duplicate names — raise ConflictError, not silent overwrite
        for existing in _projects.values():
            if existing.name == data.name:
                logger.info(
                    "Duplicate project name rejected",
                    extra={"project_name": data.name, "existing_id": existing.id},
                )
                raise ConflictError(
                    f"A project named '{data.name}' already exists",
                    details={"existing_id": existing.id},
                )

        now = datetime.now(UTC)
        project = Project(
            id=str(uuid.uuid4()),
            name=data.name,
            description=data.description,
            created_at=now,
            updated_at=now,
        )
        _projects[project.id] = project
        logger.info(
            "Project created",
            extra={"project_id": project.id, "project_name": project.name},
        )
        return project

    def update_project(self, project_id: str, data: ProjectUpdate) -> Project:
        project = self.get_project(project_id)  # Propagates NotFoundError

        if data.name is not None and data.name != project.name:
            for existing in _projects.values():
                if existing.name == data.name and existing.id != project_id:
                    raise ConflictError(
                        f"A project named '{data.name}' already exists",
                        details={"existing_id": existing.id},
                    )

        update_fields = data.model_dump(exclude_unset=True)
        if not update_fields:
            raise ValidationError(
                "At least one field must be provided for update",
                details={"provided_fields": []},
            )

        updated = project.model_copy(update={**update_fields, "updated_at": datetime.now(UTC)})
        _projects[project_id] = updated
        logger.info(
            "Project updated",
            extra={"project_id": project_id, "fields": list(update_fields)},
        )
        return updated

    def delete_project(self, project_id: str) -> None:
        if project_id not in _projects:
            raise NotFoundError("Project", project_id)
        del _projects[project_id]
        logger.info("Project deleted", extra={"project_id": project_id})
