"""Activity feed model for the workflow service."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Optional


class ActivityType(Enum):
    """Types of activities that can be recorded."""

    PROJECT_CREATED = "project_created"
    PROJECT_UPDATED = "project_updated"
    PROJECT_STATUS_CHANGED = "project_status_changed"
    PROJECT_ARCHIVED = "project_archived"
    TASK_CREATED = "task_created"
    TASK_UPDATED = "task_updated"
    TASK_STATUS_CHANGED = "task_status_changed"
    TASK_ASSIGNED = "task_assigned"
    TASK_COMPLETED = "task_completed"
    COMMENT_ADDED = "comment_added"


@dataclass
class ActivityEntry:
    """Represents a single activity entry in the feed."""

    activity_type: ActivityType
    actor: str
    entity_id: str
    entity_type: str
    description: str
    project_id: Optional[str] = None
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    changes: dict[str, dict[str, str]] = field(default_factory=dict)
    metadata: dict[str, str] = field(default_factory=dict)

    def add_change(self, field_name: str, old_value: str, new_value: str) -> None:
        """Record a field change in this activity."""
        self.changes[field_name] = {"old": old_value, "new": new_value}

    def set_metadata(self, key: str, value: str) -> None:
        """Set metadata on the activity entry."""
        if not key.strip():
            raise ValueError("Metadata key cannot be empty")
        self.metadata[key.strip()] = value

    def get_metadata(self, key: str, default: Optional[str] = None) -> Optional[str]:
        """Get metadata value by key."""
        return self.metadata.get(key.strip(), default)

    def has_changes(self) -> bool:
        """Check if this activity has recorded changes."""
        return len(self.changes) > 0

    def get_changed_fields(self) -> list[str]:
        """Return list of field names that were changed."""
        return list(self.changes.keys())

    def format_changes(self) -> str:
        """Format changes as a human-readable string."""
        if not self.changes:
            return "No changes recorded"
        parts = []
        for field_name, change in self.changes.items():
            parts.append(f"{field_name}: '{change['old']}' -> '{change['new']}'")
        return "; ".join(parts)

    def is_project_activity(self) -> bool:
        """Check if this activity is project-related."""
        return self.activity_type in (
            ActivityType.PROJECT_CREATED,
            ActivityType.PROJECT_UPDATED,
            ActivityType.PROJECT_STATUS_CHANGED,
            ActivityType.PROJECT_ARCHIVED,
        )

    def is_task_activity(self) -> bool:
        """Check if this activity is task-related."""
        return self.activity_type in (
            ActivityType.TASK_CREATED,
            ActivityType.TASK_UPDATED,
            ActivityType.TASK_STATUS_CHANGED,
            ActivityType.TASK_ASSIGNED,
            ActivityType.TASK_COMPLETED,
        )

    def summary(self) -> dict[str, str]:
        """Return a summary dict of the activity."""
        return {
            "id": self.id,
            "type": self.activity_type.value,
            "actor": self.actor,
            "entity": f"{self.entity_type}:{self.entity_id}",
            "description": self.description,
            "timestamp": self.timestamp.isoformat(),
            "changes_count": str(len(self.changes)),
        }

    def age_seconds(self) -> float:
        """Return the age of this activity in seconds."""
        return (datetime.now(timezone.utc) - self.timestamp).total_seconds()
