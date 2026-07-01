"""Base exception classes for the workflow service.

Design principles:
- Every exception carries a machine-readable `error_code` for clients to switch on.
- Every exception carries a human-readable `message` for logging/debugging.
- Optional `details` dict allows attaching structured context without leaking internals.
- The hierarchy maps cleanly to HTTP status codes via the error middleware.
"""

from __future__ import annotations

from typing import Any


class WorkflowServiceError(Exception):
    """Root exception for all workflow-service domain errors.

    Subclass this for every category of expected failure. Unexpected failures
    (programming bugs, infra issues) should remain as unhandled exceptions and
    will be caught by the global fallback handler which logs the full traceback
    and returns a generic 500.
    """

    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        message: str,
        *,
        details: dict[str, Any] | None = None,
    ) -> None:
        self.message = message
        self.details = details or {}
        super().__init__(message)


class NotFoundError(WorkflowServiceError):
    """Raised when a requested resource does not exist."""

    status_code = 404
    error_code = "NOT_FOUND"

    def __init__(self, resource_type: str, resource_id: str) -> None:
        super().__init__(
            f"{resource_type} '{resource_id}' not found",
            details={"resource_type": resource_type, "resource_id": resource_id},
        )


class ValidationError(WorkflowServiceError):
    """Raised when input fails domain-level validation beyond Pydantic checks."""

    status_code = 422
    error_code = "VALIDATION_ERROR"


class ConflictError(WorkflowServiceError):
    """Raised when an operation conflicts with existing state (e.g. duplicate name)."""

    status_code = 409
    error_code = "CONFLICT"


class ServiceUnavailableError(WorkflowServiceError):
    """Raised when a downstream dependency is unreachable or unhealthy."""

    status_code = 503
    error_code = "SERVICE_UNAVAILABLE"
