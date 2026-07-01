from .activities import router as activities_router
from .projects import router as projects_router
from .tasks import router as tasks_router

__all__ = [
    "activities_router",
    "projects_router",
    "tasks_router",
]
