from enum import StrEnum
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.schemas import ApiResponse


class ErrorCode(StrEnum):
    INVALID_INPUT = "INVALID_INPUT"
    INVALID_TOKEN = "INVALID_TOKEN"
    NO_CREDITS = "NO_CREDITS"
    GUEST_NOT_ALLOWED = "GUEST_NOT_ALLOWED"
    NOT_FOUND = "NOT_FOUND"
    UNSAFE_TOPIC = "UNSAFE_TOPIC"
    RATE_LIMITED = "RATE_LIMITED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
    NOT_IMPLEMENTED = "NOT_IMPLEMENTED"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"


# HTTP status and default message of every error code.
ERRORS: dict[ErrorCode, tuple[int, str]] = {
    ErrorCode.INVALID_INPUT: (400, "The request is invalid."),
    ErrorCode.INVALID_TOKEN: (401, "The authorization token is missing, invalid or expired."),
    ErrorCode.NO_CREDITS: (402, "There are no credits left."),
    ErrorCode.GUEST_NOT_ALLOWED: (403, "Guests cannot do this. Sign in first."),
    ErrorCode.NOT_FOUND: (404, "Not found."),
    ErrorCode.UNSAFE_TOPIC: (422, "This topic is not allowed."),
    ErrorCode.RATE_LIMITED: (429, "Too many requests. Try again later."),
    ErrorCode.INTERNAL_ERROR: (500, "Something went wrong."),
    ErrorCode.NOT_IMPLEMENTED: (501, "This endpoint is not available yet."),
    ErrorCode.SERVICE_UNAVAILABLE: (503, "The service is temporarily unavailable."),
}


class ErrorResponse(ApiResponse):
    code: ErrorCode
    message: str


class ApiError(Exception):
    """Raise anywhere to return this error to the client."""

    def __init__(self, code: ErrorCode, message: str | None = None) -> None:
        self.code = code
        self.status, default_message = ERRORS[code]
        self.message = message or default_message
        super().__init__(self.message)


def error_responses(*codes: ErrorCode) -> dict[int | str, dict[str, Any]]:
    """OpenAPI documentation for the errors an endpoint can return."""
    return {
        ERRORS[code][0]: {"model": ErrorResponse, "description": f"`{code}`: {ERRORS[code][1]}"}
        for code in codes
    }


def register_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _handle_api_error)
    app.add_exception_handler(RequestValidationError, _handle_validation_error)
    app.add_exception_handler(HTTPException, _handle_http_exception)
    app.add_exception_handler(Exception, _handle_unexpected_error)


def _error_response(
    status: int, code: ErrorCode, message: str, headers: Any = None
) -> JSONResponse:
    body = ErrorResponse(code=code, message=message)
    return JSONResponse(body.model_dump(mode="json", by_alias=True), status, headers=headers)


async def _handle_api_error(_: Request, error: Exception) -> JSONResponse:
    assert isinstance(error, ApiError)
    return _error_response(error.status, error.code, error.message)


async def _handle_validation_error(_: Request, error: Exception) -> JSONResponse:
    """Say which field is wrong and why, but never repeat the value the user sent."""
    assert isinstance(error, RequestValidationError)
    problems = []
    for item in error.errors():
        # loc starts with where the value came from: body, path, query or header.
        field = ".".join(str(part) for part in item["loc"][1:])
        reason = item["msg"].removeprefix("Value error, ")
        # A JSON syntax error has a character position here instead of a field name.
        problems.append(
            f"{field}: {reason}" if field and item["type"] != "json_invalid" else reason
        )
    return _error_response(400, ErrorCode.INVALID_INPUT, "; ".join(problems))


async def _handle_http_exception(_: Request, error: Exception) -> JSONResponse:
    """Errors raised by the framework itself, such as an unknown URL or a wrong method."""
    assert isinstance(error, HTTPException)
    if error.status_code == 404:
        code = ErrorCode.NOT_FOUND
    elif error.status_code < 500:
        code = ErrorCode.INVALID_INPUT
    else:
        code = ErrorCode.INTERNAL_ERROR
    return _error_response(error.status_code, code, error.detail, error.headers)


async def _handle_unexpected_error(_: Request, error: Exception) -> JSONResponse:
    # Starlette raises the error again after this response, so the server still logs it.
    status, message = ERRORS[ErrorCode.INTERNAL_ERROR]
    return _error_response(status, ErrorCode.INTERNAL_ERROR, message)
