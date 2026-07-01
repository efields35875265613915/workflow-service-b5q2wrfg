"""Activity feed service with proper error handling.

Key patterns:
- Pagination bounds are validated explicitly.
- Activity recording failures raise rather than silently dropping events.
- Cross-entity lookups propagate NotFoundError.
"""

from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime

from app.exceptions import NotFoundError, ValidationError
from app.models import ActivityEntry, ActivityFeed
from app.services.project_service import ProjectService

logger = logging.getLogger(__name__)

# In-memory store
_activities: list[ActivityEntry] = []

_MAX_PAGE_SIZE = 100


class ActivityService:
    def __init__(self) -> None:
        self._project_service = ProjectService()

    def get_feed(
        self,
        project_id: str,
        *,
        offset: int = 0,
        limit: int = 20,
    ) -> ActivityFeed:
        # Validate project exists — don't silently return empty feed for bad ID
        self._project_service.get_project(project_id)

        if limit < 1 or limit > _MAX_PAGE_SIZE:
            raise ValidationError(
                f"limit must be between 1 and {_MAX_PAGE_SIZE}",
                details={"provided_limit": limit, "max_limit": _MAX_PAGE_SIZE},
            )
        if offset < 0:
            raise ValidationError(
                "offset must be non-negative",
                details={"provided_offset": offset},
            )

        project_entries = [e for e in _activities if e.project_id == project_id]
        # Sort newest-first
        project_entries.sort(key=lambda e: e.timestamp, reverse=True)

        total = len(project_entries)
        page = project_entries[offset : offset + limit]
        has_more = (offset + limit) < total

        return ActivityFeed(entries=page, total=total, has_more=has_more)

    def record_activity(
        self,
        *,
        project_id: str,
        action: str,
        entity_type: str,
        entity_id: str,
        actor: str,
        metadata: dict[str, str] | None = None,
    ) -> ActivityEntry:
        # Validate inputs explicitly — never silently accept bad data
        if not action:
            raise ValidationError("action must not be empty")
        if not entity_type:
            raise ValidationError("entity_type must not be empty")
        if not entity_id:
            raise ValidationError("entity_id must not be empty")
        if not actor:
            raise ValidationError("actor must not be empty")

        # Verify project exists
        self._project_service.get_project(project_id)

        entry = ActivityEntry(
            id=str(uuid.uuid4()),
            project_id=project_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            actor=actor,
            timestamp=datetime.now(UTC),
            metadata=metadata or {},
        )
        _activities.append(entry)
        logger.info(
            "Activity recorded",
            extra={
                "activity_id": entry.id,
                "project_id": project_id,
                "action": action,
            },
        )
        return entry

    def get_activity(self, activity_id: str) -> ActivityEntry:
        for entry in _activities:
            if entry.id == activity_id:
                return entry
        raise NotFoundError("ActivityEntry", activity_id)
