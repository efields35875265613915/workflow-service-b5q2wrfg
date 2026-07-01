"""Service layer for project operations."""

from __future__ import annotations

from typing import Optional

from workflow_service.models.activity import ActivityEntry, ActivityType
from workflow_service.models.project import Project, ProjectStatus


class ProjectService:
    """Manages project lifecycle operations."""

    def __init__(self) -> None:
        self._projects: dict[str, Project] = {}
        self._activity_log: list[ActivityEntry] = []

    def create_project(
        self,
        name: str,
        description: str = "",
        owner: str = "",
        tags: Optional[list[str]] = None,
    ) -> Project:
        """Create a new project."""
        if not name.strip():
            raise ValueError("Project name cannot be empty")
        if self._find_by_name(name):
            raise ValueError(f"Project with name '{name}' already exists")
        project = Project(name=name.strip(), description=description, owner=owner)
        if tags:
            for tag in tags:
                project.add_tag(tag)
        self._projects[project.id] = project
        self._record_activity(
            ActivityType.PROJECT_CREATED,
            actor=owner or "system",
            entity_id=project.id,
            description=f"Project '{name}' created",
            project_id=project.id,
        )
        return project

    def get_project(self, project_id: str) -> Project:
        """Get a project by ID."""
        project = self._projects.get(project_id)
        if project is None:
            raise KeyError(f"Project '{project_id}' not found")
        return project

    def list_projects(
        self,
        status: Optional[ProjectStatus] = None,
        owner: Optional[str] = None,
        tag: Optional[str] = None,
    ) -> list[Project]:
        """List projects with optional filters."""
        results = list(self._projects.values())
        if status is not None:
            results = [p for p in results if p.status == status]
        if owner is not None:
            results = [p for p in results if p.owner == owner]
        if tag is not None:
            normalized_tag = tag.strip().lower()
            results = [p for p in results if normalized_tag in p.tags]
        return sorted(results, key=lambda p: p.created_at)

    def update_project(
        self,
        project_id: str,
        name: Optional[str] = None,
        description: Optional[str] = None,
        owner: Optional[str] = None,
    ) -> Project:
        """Update project fields."""
        project = self.get_project(project_id)
        changes: dict[str, dict[str, str]] = {}
        if name is not None:
            if not name.strip():
                raise ValueError("Project name cannot be empty")
            existing = self._find_by_name(name)
            if existing and existing.id != project_id:
                raise ValueError(f"Project with name '{name}' already exists")
            changes["name"] = {"old": project.name, "new": name.strip()}
            project.name = name.strip()
        if description is not None:
            changes["description"] = {"old": project.description, "new": description}
            project.description = description
        if owner is not None:
            changes["owner"] = {"old": project.owner, "new": owner}
            project.owner = owner
        project._touch()
        if changes:
            activity = self._record_activity(
                ActivityType.PROJECT_UPDATED,
                actor=project.owner or "system",
                entity_id=project.id,
                description=f"Project '{project.name}' updated",
                project_id=project.id,
            )
            for field_name, change in changes.items():
                activity.add_change(field_name, change["old"], change["new"])
        return project

    def change_status(
        self, project_id: str, new_status: ProjectStatus, actor: str = "system"
    ) -> Project:
        """Change a project's status."""
        project = self.get_project(project_id)
        old_status = project.status
        if new_status == ProjectStatus.ACTIVE:
            project.activate()
        elif new_status == ProjectStatus.COMPLETED:
            project.complete()
        elif new_status == ProjectStatus.ARCHIVED:
            project.archive()
        elif new_status == ProjectStatus.ON_HOLD:
            project.hold()
        elif new_status == ProjectStatus.DRAFT:
            raise ValueError("Cannot change status back to draft")
        activity = self._record_activity(
            ActivityType.PROJECT_STATUS_CHANGED,
            actor=actor,
            entity_id=project.id,
            description=f"Project status changed from {old_status.value} to {new_status.value}",
            project_id=project.id,
        )
        activity.add_change("status", old_status.value, new_status.value)
        return project

    def delete_project(self, project_id: str) -> None:
        """Delete a project."""
        project = self.get_project(project_id)
        if project.status == ProjectStatus.ACTIVE:
            raise ValueError("Cannot delete an active project")
        del self._projects[project_id]

    def get_activity_log(self, project_id: Optional[str] = None) -> list[ActivityEntry]:
        """Get activity log, optionally filtered by project."""
        if project_id is not None:
            return [a for a in self._activity_log if a.project_id == project_id]
        return list(self._activity_log)

    def search_projects(self, query: str) -> list[Project]:
        """Search projects by name or description."""
        query_lower = query.lower().strip()
        if not query_lower:
            return []
        return [
            p
            for p in self._projects.values()
            if query_lower in p.name.lower() or query_lower in p.description.lower()
        ]

    def get_project_count(self) -> int:
        """Return total number of projects."""
        return len(self._projects)

    def get_projects_by_status(self) -> dict[str, int]:
        """Return count of projects grouped by status."""
        counts: dict[str, int] = {}
        for project in self._projects.values():
            key = project.status.value
            counts[key] = counts.get(key, 0) + 1
        return counts

    def _find_by_name(self, name: str) -> Optional[Project]:
        """Find a project by name (case-insensitive)."""
        name_lower = name.strip().lower()
        for project in self._projects.values():
            if project.name.lower() == name_lower:
                return project
        return None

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
            entity_type="project",
            description=description,
            project_id=project_id,
        )
        self._activity_log.append(entry)
        return entry
