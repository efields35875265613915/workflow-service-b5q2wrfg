"""Tests for the ProjectService."""

import pytest

from workflow_service.models.project import ProjectStatus
from workflow_service.services.project_service import ProjectService


@pytest.fixture
def svc():
    return ProjectService()


@pytest.fixture
def active_project(svc):
    p = svc.create_project("Alpha", owner="alice")
    svc.change_status(p.id, ProjectStatus.ACTIVE, actor="alice")
    return p


class TestCreateProject:
    def test_basic_create(self, svc):
        p = svc.create_project("Alpha", description="First project", owner="alice")
        assert p.name == "Alpha"
        assert p.description == "First project"
        assert p.owner == "alice"
        assert p.status == ProjectStatus.DRAFT

    def test_create_with_tags(self, svc):
        p = svc.create_project("Beta", tags=["backend", "api"])
        assert "backend" in p.tags
        assert "api" in p.tags

    def test_empty_name_raises(self, svc):
        with pytest.raises(ValueError, match="cannot be empty"):
            svc.create_project("")

    def test_duplicate_name_raises(self, svc):
        svc.create_project("Alpha")
        with pytest.raises(ValueError, match="already exists"):
            svc.create_project("Alpha")

    def test_create_records_activity(self, svc):
        p = svc.create_project("Gamma", owner="bob")
        log = svc.get_activity_log(project_id=p.id)
        assert len(log) == 1
        assert log[0].description == "Project 'Gamma' created"


class TestGetProject:
    def test_get_existing(self, svc):
        p = svc.create_project("Alpha")
        fetched = svc.get_project(p.id)
        assert fetched.name == "Alpha"

    def test_get_missing_raises(self, svc):
        with pytest.raises(KeyError, match="not found"):
            svc.get_project("nonexistent")


class TestListProjects:
    def test_list_all(self, svc):
        svc.create_project("A")
        svc.create_project("B")
        assert len(svc.list_projects()) == 2

    def test_filter_by_status(self, svc, active_project):
        svc.create_project("Draft One")
        result = svc.list_projects(status=ProjectStatus.ACTIVE)
        assert len(result) == 1
        assert result[0].id == active_project.id

    def test_filter_by_owner(self, svc):
        svc.create_project("A", owner="alice")
        svc.create_project("B", owner="bob")
        result = svc.list_projects(owner="alice")
        assert len(result) == 1

    def test_filter_by_tag(self, svc):
        svc.create_project("A", tags=["backend"])
        svc.create_project("B", tags=["frontend"])
        result = svc.list_projects(tag="backend")
        assert len(result) == 1
        assert result[0].name == "A"


class TestUpdateProject:
    def test_update_name(self, svc):
        p = svc.create_project("Alpha")
        updated = svc.update_project(p.id, name="Alpha v2")
        assert updated.name == "Alpha v2"

    def test_update_description(self, svc):
        p = svc.create_project("Alpha")
        updated = svc.update_project(p.id, description="New desc")
        assert updated.description == "New desc"

    def test_update_owner(self, svc):
        p = svc.create_project("Alpha", owner="alice")
        updated = svc.update_project(p.id, owner="bob")
        assert updated.owner == "bob"

    def test_update_empty_name_raises(self, svc):
        p = svc.create_project("Alpha")
        with pytest.raises(ValueError, match="cannot be empty"):
            svc.update_project(p.id, name="")

    def test_update_duplicate_name_raises(self, svc):
        svc.create_project("Alpha")
        p2 = svc.create_project("Beta")
        with pytest.raises(ValueError, match="already exists"):
            svc.update_project(p2.id, name="Alpha")

    def test_update_records_activity(self, svc):
        p = svc.create_project("Alpha")
        svc.update_project(p.id, name="Alpha v2")
        log = svc.get_activity_log(project_id=p.id)
        assert len(log) == 2
        assert log[1].has_changes()


class TestChangeStatus:
    def test_activate(self, svc):
        p = svc.create_project("Alpha")
        svc.change_status(p.id, ProjectStatus.ACTIVE)
        assert p.status == ProjectStatus.ACTIVE

    def test_complete(self, svc, active_project):
        svc.change_status(active_project.id, ProjectStatus.COMPLETED)
        assert active_project.status == ProjectStatus.COMPLETED

    def test_hold(self, svc, active_project):
        svc.change_status(active_project.id, ProjectStatus.ON_HOLD)
        assert active_project.status == ProjectStatus.ON_HOLD

    def test_archive_completed(self, svc, active_project):
        svc.change_status(active_project.id, ProjectStatus.COMPLETED)
        svc.change_status(active_project.id, ProjectStatus.ARCHIVED)
        assert active_project.status == ProjectStatus.ARCHIVED

    def test_change_to_draft_raises(self, svc):
        p = svc.create_project("Alpha")
        with pytest.raises(ValueError, match="Cannot change status back to draft"):
            svc.change_status(p.id, ProjectStatus.DRAFT)

    def test_status_change_records_activity(self, svc):
        p = svc.create_project("Alpha")
        svc.change_status(p.id, ProjectStatus.ACTIVE)
        log = svc.get_activity_log(project_id=p.id)
        assert any("status changed" in a.description for a in log)


class TestDeleteProject:
    def test_delete_draft(self, svc):
        p = svc.create_project("Alpha")
        svc.delete_project(p.id)
        with pytest.raises(KeyError):
            svc.get_project(p.id)

    def test_delete_active_raises(self, svc, active_project):
        with pytest.raises(ValueError, match="Cannot delete an active"):
            svc.delete_project(active_project.id)


class TestSearchProjects:
    def test_search_by_name(self, svc):
        svc.create_project("Alpha Backend")
        svc.create_project("Beta Frontend")
        results = svc.search_projects("alpha")
        assert len(results) == 1
        assert results[0].name == "Alpha Backend"

    def test_search_by_description(self, svc):
        svc.create_project("Alpha", description="backend api service")
        results = svc.search_projects("backend")
        assert len(results) == 1

    def test_empty_query(self, svc):
        svc.create_project("Alpha")
        assert svc.search_projects("") == []


class TestProjectStats:
    def test_count(self, svc):
        assert svc.get_project_count() == 0
        svc.create_project("A")
        svc.create_project("B")
        assert svc.get_project_count() == 2

    def test_by_status(self, svc, active_project):
        svc.create_project("Draft One")
        stats = svc.get_projects_by_status()
        assert stats["active"] == 1
        assert stats["draft"] == 1


class TestActivityLog:
    def test_get_all_activity(self, svc):
        svc.create_project("A")
        svc.create_project("B")
        log = svc.get_activity_log()
        assert len(log) == 2
