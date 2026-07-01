"""Error-handling middleware.

This is the central safety net that ensures NO error is silently swallowed.
Every exception — expected or unexpected — is caught, logged with full context,
and translated into a structured JSON response.

Anti-patterns this prevents:
- Bare `except: pass` swallowing errors silently.
- Returning 200 with an empty body when an operation fails.
- Leaking stack traces or internal details to clients.
- Inconsistent error response formats across endpoints.
"""

from __future__ import annotations

import logging
import traceback
import uuid

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware, RequestResponseEndpoint
from starlette.responses import Response

from app.exceptions import WorkflowServiceError

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware(BaseHTTPMiddleware):
    """Catches all exceptions and returns structured error responses."""

    async def dispatch(self, request: Request, call_next: RequestResponseEndpoint) -> Response:
        try:
            return await call_next(request)
        except WorkflowServiceError as exc:
            # Expected domain error — log at warning, return structured response
            request_id = str(uuid.uuid4())
            logger.warning(
                "Domain error: %s",
                exc.message,
                extra={
                    "error_code": exc.error_code,
                    "status_code": exc.status_code,
                    "request_id": request_id,
                    "path": request.url.path,
                    "method": request.method,
                    "details": exc.details,
                },
            )
            return JSONResponse(
                status_code=exc.status_code,
                content={
                    "error": {
                        "code": exc.error_code,
                        "message": exc.message,
                        "details": exc.details,
                        "request_id": request_id,
                    }
                },
            )
        except Exception as exc:
            # Unexpected error — log full traceback at error level, return generic 500
            request_id = str(uuid.uuid4())
            logger.error(
                "Unhandled exception: %s",
                str(exc),
                extra={
                    "request_id": request_id,
                    "path": request.url.path,
                    "method": request.method,
                    "traceback": traceback.format_exc(),
                },
                exc_info=True,
            )
            return JSONResponse(
                status_code=500,
                content={
                    "error": {
                        "code": "INTERNAL_ERROR",
                        "message": "An unexpected error occurred",
                        "details": {},
                        "request_id": request_id,
                    }
                },
            )
