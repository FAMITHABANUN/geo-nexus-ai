"""Consistent, safe error handling for the GEO NEXUS AI API.

* Validation errors never echo submitted values (for example passwords).
* Database and unexpected errors are logged server-side with a request
  id and returned as generic messages: no SQL, paths or stack traces.
* The catch-all boundary is a middleware placed *inside* CORS so that
  browsers can still read the JSON error body.
"""

from __future__ import annotations

import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, OperationalError, SQLAlchemyError
from starlette.middleware.base import BaseHTTPMiddleware


logger = logging.getLogger("geo_nexus.errors")


def _request_id(request: Request) -> str:
    return getattr(request.state, "request_id", "unknown")


class ErrorBoundaryMiddleware(BaseHTTPMiddleware):
    """Assign a request id, add safe headers, and catch unexpected errors."""

    async def dispatch(self, request: Request, call_next):
        request.state.request_id = uuid.uuid4().hex[:12]

        try:
            response = await call_next(request)

        except Exception:
            logger.exception(
                "Unhandled error [request_id=%s] %s %s",
                request.state.request_id,
                request.method,
                request.url.path
            )

            response = JSONResponse(
                status_code=500,
                content={
                    "detail": "An internal error occurred.",
                    "request_id": request.state.request_id
                }
            )

        response.headers["X-Request-ID"] = request.state.request_id
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")

        if request.url.path.startswith("/auth"):
            response.headers.setdefault("Cache-Control", "no-store")

        return response


def install_error_handlers(app: FastAPI) -> None:

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request,
        exc: RequestValidationError
    ):
        # Keep location, message and type; drop "input" and "ctx" so that
        # submitted values are never reflected back.
        errors = [
            {
                "loc": list(error.get("loc", ())),
                "msg": str(error.get("msg", "Invalid value.")),
                "type": str(error.get("type", "value_error")),
            }
            for error in exc.errors()
        ]

        return JSONResponse(status_code=422, content={"detail": errors})

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError):
        logger.warning(
            "Integrity error [request_id=%s] %s %s",
            _request_id(request),
            request.method,
            request.url.path,
            exc_info=exc
        )

        return JSONResponse(
            status_code=409,
            content={
                "detail": "The request conflicts with existing data.",
                "request_id": _request_id(request)
            }
        )

    @app.exception_handler(OperationalError)
    async def operational_error_handler(
        request: Request,
        exc: OperationalError
    ):
        logger.error(
            "Database unavailable [request_id=%s] %s %s",
            _request_id(request),
            request.method,
            request.url.path,
            exc_info=exc
        )

        return JSONResponse(
            status_code=503,
            headers={"Retry-After": "5"},
            content={
                "detail": "The service is temporarily busy. Please try again.",
                "request_id": _request_id(request)
            }
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(request: Request, exc: SQLAlchemyError):
        logger.error(
            "Database error [request_id=%s] %s %s",
            _request_id(request),
            request.method,
            request.url.path,
            exc_info=exc
        )

        return JSONResponse(
            status_code=500,
            content={
                "detail": "A database error occurred.",
                "request_id": _request_id(request)
            }
        )
