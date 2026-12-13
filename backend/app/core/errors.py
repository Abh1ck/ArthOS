from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.services.common import (
    ServiceConflictError,
    ServiceNotFoundError,
    ServiceValidationError,
)

logger = logging.getLogger(__name__)


def _request_id(request: Request) -> str:
    request_id = getattr(request.state, "request_id", None)
    if request_id is None:
        request_id = str(uuid4())
        request.state.request_id = request_id
    return request_id


def _error_response(
    request: Request,
    status_code: int,
    code: str,
    message: str,
    details: Any = None,
    headers: Mapping[str, str] | None = None,
) -> JSONResponse:
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "request_id": _request_id(request),
    }
    if details is not None:
        error["details"] = details
    response_headers = dict(headers or {})
    response_headers["X-Request-ID"] = error["request_id"]
    return JSONResponse(
        status_code=status_code,
        content={"error": error},
        headers=response_headers,
    )


def install_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        return _error_response(
            request,
            422,
            "validation_error",
            "Request validation failed.",
            [
                {
                    "location": list(error.get("loc", ())),
                    "message": error.get("msg", "Invalid value."),
                    "type": error.get("type", "validation_error"),
                }
                for error in exc.errors()
            ],
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        detail = exc.detail
        if isinstance(detail, Mapping):
            code = str(detail.get("code", "http_error"))
            message = str(detail.get("message", "The request could not be completed."))
        else:
            code = "http_error"
            message = str(detail)
        return _error_response(
            request,
            exc.status_code,
            code,
            message,
            headers=exc.headers,
        )

    @app.exception_handler(ServiceNotFoundError)
    async def handle_service_not_found(
        request: Request,
        _exc: ServiceNotFoundError,
    ) -> JSONResponse:
        del _exc
        return _error_response(
            request,
            404,
            "not_found",
            "The requested record was not found.",
        )

    @app.exception_handler(ServiceConflictError)
    async def handle_service_conflict(
        request: Request,
        exc: ServiceConflictError,
    ) -> JSONResponse:
        return _error_response(
            request,
            409,
            "conflict",
            str(exc),
        )

    @app.exception_handler(ServiceValidationError)
    async def handle_service_validation(
        request: Request,
        exc: ServiceValidationError,
    ) -> JSONResponse:
        return _error_response(
            request,
            422,
            "business_rule_violation",
            str(exc),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        request_id = _request_id(request)
        logger.error(
            "Unhandled request error type=%s request_id=%s",
            type(_exc).__name__,
            request_id,
            exc_info=(_exc.__class__, _exc, _exc.__traceback__),
        )
        return _error_response(
            request,
            500,
            "internal_error",
            "An unexpected server error occurred.",
        )
