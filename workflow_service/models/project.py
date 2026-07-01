"""Project model for the workflow service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class ProjectStatus(Enum):
    """Status of a project."""

    DRAFT = "draft"
    ACTIVE = "active"
    ON_HOLD = "on_hold"
    COMPLETED = "completed"
    ARCHIVED = "archived"


@dataclass
class Project:
    """Represents a project in the workflow system."""

    name: str
    description: str = ""
    status: ProjectStatus = ProjectStatus.DRAFT
    owner: str = ""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    tags: list[str] = field(default_factory=list)
    metadata: dict[str, str] = field(default_factory=dict)

    def activate(self) -> None:
        """Transition the project to active status."""
        if self.status == ProjectStatus.ARCHIVED:
            raise ValueError("Cannot activate an archived project")
        if self.status == ProjectStatus.COMPLETED:
            raise ValueError("Cannot activate a completed project")
        self.status = ProjectStatus.ACTIVE
        self._touch()

    def complete(self) -> None:
        """Mark the project as completed."""
        if self.status != ProjectStatus.ACTIVE:
            raise ValueError("Only active projects can be completed")
        self.status = ProjectStatus.COMPLETED
        self._touch()

    def archive(self) -> None:
        """Archive the project."""
        if self.status == ProjectStatus.ACTIVE:
            raise ValueError("Cannot archive an active project; complete it first")
        self.status = ProjectStatus.ARCHIVED
        self._touch()

    def hold(self) -> None:
        """Put the project on hold."""
        if self.status != ProjectStatus.ACTIVE:
            raise ValueError("Only active projects can be put on hold")
        self.status = ProjectStatus.ON_HOLD
        self._touch()

    def resume(self) -> None:
        """Resume a project that is on hold."""
        if self.status != ProjectStatus.ON_HOLD:
            raise ValueError("Only on-hold projects can be resumed")
        self.status = ProjectStatus.ACTIVE
        self._touch()

    def add_tag(self, tag: str) -> None:
        """Add a tag to the project."""
        normalized = tag.strip().lower()
        if not normalized:
            raise ValueError("Tag cannot be empty")
        if normalized in self.tags:
            return
        self.tags.append(normalized)
        self._touch()

    def remove_tag(self, tag: str) -> None:
        """Remove a tag from the project."""
        normalized = tag.strip().lower()
        if normalized not in self.tags:
            raise ValueError(f"Tag '{normalized}' not found")
        self.tags.remove(normalized)
        self._touch()

    def set_metadata(self, key: str, value: str) -> None:
        """Set a metadata key-value pair."""
        if not key.strip():
            raise ValueError("Metadata key cannot be empty")
        self.metadata[key.strip()] = value
        self._touch()

    def get_metadata(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get a metadata value by key."""
        return self.metadata.get(key.strip(), default)

    def is_terminal(self) -> bool:
        """Check if the project is in a terminal state."""
        return self.status in (ProjectStatus.COMPLETED, ProjectStatus.ARCHIVED)

    def summary(self) -> dict[str, str]:
        """Return a summary dict of the project."""
        return {
            "id": self.id,
            "name": self.name,
            "status": self.status.value,
            "owner": self.owner,
            "tags": ", ".join(self.tags) if self.tags else "none",
            "created_at": self.created_at.isoformat(),
        }

    def _touch(self) -> None:
        """Update the updated_at timestamp."""
        self.updated_at = datetime.now(timezone.utc)
