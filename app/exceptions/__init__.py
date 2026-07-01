"""Custom exception hierarchy for the workflow service.

All application-level exceptions inherit from WorkflowServiceError so they can be
caught and translated into proper HTTP responses by the error middleware. This
ensures errors are NEVER silently swallowed — every failure path produces a
structured, logged response.
"""

from .base import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    ValidationError,
    WorkflowServiceError,
)

__all__ = [
    "ConflictError",
    "NotFoundError",
    "ServiceUnavailableError",
    "ValidationError",
    "WorkflowServiceError",
]
