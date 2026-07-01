"""Service layer for activity feed operations."""

from __future__ import annotations

from datetime import datetime
from typing import Optional

from workflow_service.models.activity import ActivityEntry, ActivityType


class ActivityService:
    """Manages the activity feed across all projects and tasks."""

    def __init__(self) -> None:
        self._entries: list[ActivityEntry] = []

    def record(
        self,
        activity_type: ActivityType,
        actor: str,
        entity_id: str,
        entity_type: str,
        description: str,
        project_id: Optional[str] = None,
        changes: Optional[dict[str, dict[str, str]]] = None,
        metadata: Optional[dict[str, str]] = None,
    ) -> ActivityEntry:
        """Record a new activity entry."""
        if not actor.strip():
            raise ValueError("Actor cannot be empty")
        if not entity_id.strip():
            raise ValueError("Entity ID cannot be empty")
        if not description.strip():
            raise ValueError("Description cannot be empty")

        entry = ActivityEntry(
            activity_type=activity_type,
            actor=actor.strip(),
            entity_id=entity_id.strip(),
            entity_type=entity_type.strip(),
            description=description.strip(),
            project_id=project_id,
        )

        if changes:
            for field_name, change in changes.items():
                entry.add_change(field_name, change["old"], change["new"])

        if metadata:
            for key, value in metadata.items():
                entry.set_metadata(key, value)

        self._entries.append(entry)
        return entry

    def get_feed(
        self,
        project_id: Optional[str] = None,
        actor: Optional[str] = None,
        activity_type: Optional[ActivityType] = None,
        entity_type: Optional[str] = None,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[ActivityEntry]:
        """Get activity feed with optional filters and pagination."""
        results = list(self._entries)

        if project_id is not None:
            results = [e for e in results if e.project_id == project_id]
        if actor is not None:
            results = [e for e in results if e.actor == actor]
        if activity_type is not None:
            results = [e for e in results if e.activity_type == activity_type]
        if entity_type is not None:
            results = [e for e in results if e.entity_type == entity_type]
        if since is not None:
            results = [e for e in results if e.timestamp >= since]
        if until is not None:
            results = [e for e in results if e.timestamp <= until]

        results.sort(key=lambda e: e.timestamp, reverse=True)
        return results[offset : offset + limit]

    def get_entry(self, entry_id: str) -> ActivityEntry:
        """Get a specific activity entry by ID."""
        for entry in self._entries:
            if entry.id == entry_id:
                return entry
        raise KeyError(f"Activity entry '{entry_id}' not found")

    def get_entity_history(
        self, entity_id: str, entity_type: Optional[str] = None
    ) -> list[ActivityEntry]:
        """Get all activity entries for a specific entity."""
        results = [e for e in self._entries if e.entity_id == entity_id]
        if entity_type is not None:
            results = [e for e in results if e.entity_type == entity_type]
        return sorted(results, key=lambda e: e.timestamp)

    def get_actor_activity(self, actor: str, limit: int = 50) -> list[ActivityEntry]:
        """Get recent activity by a specific actor."""
        results = [e for e in self._entries if e.actor == actor]
        results.sort(key=lambda e: e.timestamp, reverse=True)
        return results[:limit]

    def get_project_timeline(self, project_id: str) -> list[ActivityEntry]:
        """Get chronological activity timeline for a project."""
        results = [e for e in self._entries if e.project_id == project_id]
        return sorted(results, key=lambda e: e.timestamp)

    def count_activities(
        self,
        project_id: Optional[str] = None,
        activity_type: Optional[ActivityType] = None,
        since: Optional[datetime] = None,
    ) -> int:
        """Count activities with optional filters."""
        results = self._entries
        if project_id is not None:
            results = [e for e in results if e.project_id == project_id]
        if activity_type is not None:
            results = [e for e in results if e.activity_type == activity_type]
        if since is not None:
            results = [e for e in results if e.timestamp >= since]
        return len(results)

    def get_activity_summary(self, project_id: Optional[str] = None) -> dict[str, int]:
        """Get a summary of activity counts by type."""
        entries = self._entries
        if project_id is not None:
            entries = [e for e in entries if e.project_id == project_id]
        summary: dict[str, int] = {}
        for entry in entries:
            key = entry.activity_type.value
            summary[key] = summary.get(key, 0) + 1
        return summary

    def get_recent_actors(self, limit: int = 10) -> list[str]:
        """Get list of recently active actors."""
        seen: dict[str, datetime] = {}
        for entry in self._entries:
            if entry.actor not in seen or entry.timestamp > seen[entry.actor]:
                seen[entry.actor] = entry.timestamp
        sorted_actors = sorted(seen.keys(), key=lambda a: seen[a], reverse=True)
        return sorted_actors[:limit]

    def clear_before(self, cutoff: datetime) -> int:
        """Remove all entries before a given timestamp. Returns count removed."""
        original_count = len(self._entries)
        self._entries = [e for e in self._entries if e.timestamp >= cutoff]
        return original_count - len(self._entries)

    def export_feed(self, project_id: Optional[str] = None) -> list[dict[str, str]]:
        """Export the activity feed as a list of summary dicts."""
        entries = self._entries
        if project_id is not None:
            entries = [e for e in entries if e.project_id == project_id]
        return [e.summary() for e in sorted(entries, key=lambda e: e.timestamp)]

    @property
    def total_entries(self) -> int:
        """Return total number of entries."""
        return len(self._entries)
