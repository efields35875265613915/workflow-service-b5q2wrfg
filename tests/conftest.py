from __future__ import annotations

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import create_app
from app.services.activity_service import _activities
from app.services.project_service import _projects
from app.services.task_service import _tasks


@pytest.fixture(autouse=True)
def _clear_stores():
    """Reset in-memory stores between tests."""
    _projects.clear()
    _tasks.clear()
    _activities.clear()
    yield
    _projects.clear()
    _tasks.clear()
    _activities.clear()


@pytest.fixture
def app():
    return create_app()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c
