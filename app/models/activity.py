from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel


class ActivityEntry(BaseModel):
    id: str
    project_id: str
    action: str
    entity_type: str
    entity_id: str
    actor: str
    timestamp: datetime
    metadata: dict[str, str] = {}


class ActivityFeed(BaseModel):
    entries: list[ActivityEntry]
    total: int
    has_more: bool
