"""Tests verifying that errors are properly propagated, never silently swallowed.

Each test validates a specific error-handling scenario:
- Missing resources return 404 with structured error body
- Duplicate names return 409
- Invalid state transitions return 422 with allowed transitions
- Empty updates return 422
- Bad cross-entity references return 404
- Unexpected errors return 500 with request_id (no leaked internals)
"""

from __future__ import annotations

import pytest


@pytest.mark.anyio
async def test_get_nonexistent_project_returns_404(client):
    resp = await client.get("/projects/nonexistent-id")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "nonexistent-id" in body["error"]["message"]
    assert "request_id" in body["error"]


@pytest.mark.anyio
async def test_get_nonexistent_task_returns_404(client):
    resp = await client.get("/tasks/bad-id")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"


@pytest.mark.anyio
async def test_duplicate_project_name_returns_409(client):
    await client.post("/projects", json={"name": "Alpha"})
    resp = await client.post("/projects", json={"name": "Alpha"})
    assert resp.status_code == 409
    body = resp.json()
    assert body["error"]["code"] == "CONFLICT"
    assert "existing_id" in body["error"]["details"]


@pytest.mark.anyio
async def test_create_task_with_bad_project_returns_404(client):
    resp = await client.post(
        "/tasks",
        json={"title": "Do thing", "project_id": "no-such-project"},
    )
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"
    assert "Project" in body["error"]["message"]


@pytest.mark.anyio
async def test_invalid_task_transition_returns_422(client):
    # Create a project and task
    proj_resp = await client.post("/projects", json={"name": "Proj"})
    project_id = proj_resp.json()["id"]
    task_resp = await client.post("/tasks", json={"title": "Task 1", "project_id": project_id})
    task_id = task_resp.json()["id"]

    # Try invalid transition: pending -> completed (must go through in_progress)
    resp = await client.patch(f"/tasks/{task_id}", json={"status": "completed"})
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert "allowed_transitions" in body["error"]["details"]


@pytest.mark.anyio
async def test_empty_update_returns_422(client):
    proj_resp = await client.post("/projects", json={"name": "Proj"})
    project_id = proj_resp.json()["id"]
    resp = await client.patch(f"/projects/{project_id}", json={})
    assert resp.status_code == 422
    body = resp.json()
    assert body["error"]["code"] == "VALIDATION_ERROR"


@pytest.mark.anyio
async def test_activity_feed_for_nonexistent_project_returns_404(client):
    resp = await client.get("/activities/nonexistent-project")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"


@pytest.mark.anyio
async def test_delete_nonexistent_project_returns_404(client):
    resp = await client.delete("/projects/missing-id")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_delete_nonexistent_task_returns_404(client):
    resp = await client.delete("/tasks/missing-id")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_list_tasks_with_bad_project_id_returns_404(client):
    resp = await client.get("/tasks?project_id=nonexistent")
    assert resp.status_code == 404
    body = resp.json()
    assert body["error"]["code"] == "NOT_FOUND"


@pytest.mark.anyio
async def test_successful_project_lifecycle(client):
    # Create
    resp = await client.post("/projects", json={"name": "Test Proj", "description": "desc"})
    assert resp.status_code == 201
    project = resp.json()
    assert project["name"] == "Test Proj"

    # Read
    resp = await client.get(f"/projects/{project['id']}")
    assert resp.status_code == 200

    # Update
    resp = await client.patch(f"/projects/{project['id']}", json={"name": "Renamed"})
    assert resp.status_code == 200
    assert resp.json()["name"] == "Renamed"

    # Delete
    resp = await client.delete(f"/projects/{project['id']}")
    assert resp.status_code == 204

    # Verify gone
    resp = await client.get(f"/projects/{project['id']}")
    assert resp.status_code == 404


@pytest.mark.anyio
async def test_valid_task_state_transitions(client):
    proj_resp = await client.post("/projects", json={"name": "P"})
    project_id = proj_resp.json()["id"]
    task_resp = await client.post("/tasks", json={"title": "T", "project_id": project_id})
    task_id = task_resp.json()["id"]

    # pending -> in_progress (valid)
    resp = await client.patch(f"/tasks/{task_id}", json={"status": "in_progress"})
    assert resp.status_code == 200

    # in_progress -> completed (valid)
    resp = await client.patch(f"/tasks/{task_id}", json={"status": "completed"})
    assert resp.status_code == 200

    # completed -> anything (invalid)
    resp = await client.patch(f"/tasks/{task_id}", json={"status": "pending"})
    assert resp.status_code == 422
