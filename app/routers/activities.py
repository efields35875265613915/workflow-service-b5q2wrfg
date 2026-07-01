"""Activity feed endpoints.

Error handling approach:
- Pagination parameters are validated in the service layer with clear error messages.
- Invalid project references raise NotFoundError — no silent empty feeds.
"""

from __future__ import annotations

from fastapi import APIRouter, Query

from app.models import ActivityEntry, ActivityFeed
from app.services import ActivityService

router = APIRouter(prefix="/activities", tags=["activities"])

_service = ActivityService()


@router.get("/{project_id}", response_model=ActivityFeed)
def get_activity_feed(
    project_id: str,
    offset: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
) -> ActivityFeed:
    # NotFoundError propagates if project doesn't exist
    # ValidationError propagates for bad pagination params
    return _service.get_feed(project_id, offset=offset, limit=limit)


@router.get("/entry/{activity_id}", response_model=ActivityEntry)
def get_activity_entry(activity_id: str) -> ActivityEntry:
    return _service.get_activity(activity_id)
