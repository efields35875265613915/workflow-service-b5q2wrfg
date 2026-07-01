"""Application entry point.

Configures structured logging and registers all middleware/routers.
The error-handling middleware is registered FIRST so it wraps all routes.
"""

from __future__ import annotations

import logging
import sys

from fastapi import FastAPI

from app.middleware import ErrorHandlingMiddleware
from app.routers import activities_router, projects_router, tasks_router


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
        stream=sys.stdout,
    )


def create_app() -> FastAPI:
    _configure_logging()

    app = FastAPI(
        title="Workflow Service",
        description="API service for projects, tasks, and activity feeds.",
        version="0.1.0",
    )

    # Error middleware must be added first to catch all downstream exceptions
    app.add_middleware(ErrorHandlingMiddleware)

    app.include_router(projects_router)
    app.include_router(tasks_router)
    app.include_router(activities_router)

    @app.get("/health")
    def health_check() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
