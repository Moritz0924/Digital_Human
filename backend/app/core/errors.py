from __future__ import annotations

import logging
import time
from uuid import uuid4
from typing import Optional

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.schemas.api_contract import ApiError, ApiErrorResponse, ApiSuccessResponse


logger = logging.getLogger(__name__)


class ApiException(Exception):
    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = 400,
        details: Optional[dict] = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


def make_request_id() -> str:
    return f"req_{int(time.time() * 1000)}_{uuid4().hex[:8]}"


def get_request_id(request: Optional[Request]) -> str:
    if request is None:
        return make_request_id()
    request_id = getattr(request.state, "request_id", None)
    if request_id:
        return request_id
    header_id = request.headers.get("x-request-id")
    return header_id or make_request_id()


async def request_id_middleware(request: Request, call_next):
    request.state.request_id = request.headers.get("x-request-id") or make_request_id()
    response = await call_next(request)
    response.headers["x-request-id"] = request.state.request_id
    return response


def success_response(request: Request, data):
    if isinstance(data, BaseModel):
        encoded_data = data.model_dump(mode="json")
    else:
        encoded_data = data
    payload = ApiSuccessResponse(request_id=get_request_id(request), data=encoded_data)
    return JSONResponse(content=jsonable_encoder(payload))


def error_response(
    request: Optional[Request],
    code: str,
    message: str,
    status_code: int = 400,
    details: Optional[dict] = None,
):
    payload = ApiErrorResponse(
        request_id=get_request_id(request),
        error=ApiError(code=code, message=message, details=details),
    )
    return JSONResponse(status_code=status_code, content=jsonable_encoder(payload))


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(ApiException)
    async def handle_api_exception(request: Request, exc: ApiException):
        return error_response(
            request=request,
            code=exc.code,
            message=exc.message,
            status_code=exc.status_code,
            details=exc.details,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(request: Request, exc: RequestValidationError):
        return error_response(
            request=request,
            code="VALIDATION_ERROR",
            message="Request validation failed.",
            status_code=422,
            details={"errors": exc.errors()},
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(request: Request, exc: StarletteHTTPException):
        if exc.status_code == 404:
            return error_response(
                request=request,
                code="NOT_FOUND",
                message="API endpoint not found.",
                status_code=404,
            )
        return error_response(
            request=request,
            code="INTERNAL_ERROR",
            message="HTTP error.",
            status_code=exc.status_code,
            details={"status_code": exc.status_code},
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(request: Request, exc: Exception):
        logger.exception("Unhandled backend error", extra={"request_id": get_request_id(request)})
        return error_response(
            request=request,
            code="INTERNAL_ERROR",
            message="Unexpected server error.",
            status_code=500,
        )
