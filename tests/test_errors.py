import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.errors import ERRORS, ApiError, ErrorCode, register_error_handlers

app = FastAPI()
register_error_handlers(app)


@app.get("/errors/{code}")
def raise_api_error(code: ErrorCode) -> None:
    raise ApiError(code)


@app.get("/crash")
def crash() -> None:
    raise RuntimeError("internal detail")


client = TestClient(app, raise_server_exceptions=False)


@pytest.mark.parametrize(
    ("code", "status"),
    [
        ("INVALID_INPUT", 400),
        ("INVALID_TOKEN", 401),
        ("NO_CREDITS", 402),
        ("GUEST_NOT_ALLOWED", 403),
        ("NOT_FOUND", 404),
        ("UNSAFE_TOPIC", 422),
        ("RATE_LIMITED", 429),
        ("INTERNAL_ERROR", 500),
        ("NOT_IMPLEMENTED", 501),
        ("SERVICE_UNAVAILABLE", 503),
    ],
)
def test_every_code_has_its_status_and_the_shared_shape(code: str, status: int) -> None:
    response = client.get(f"/errors/{code}")

    assert response.status_code == status
    assert response.json() == {"code": code, "message": ERRORS[ErrorCode(code)][1]}


def test_unknown_url_uses_the_shared_shape() -> None:
    response = client.get("/unknown")

    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "message": "Not Found"}


def test_wrong_method_uses_the_shared_shape() -> None:
    response = client.post("/crash")

    assert response.status_code == 405
    assert response.json() == {"code": "INVALID_INPUT", "message": "Method Not Allowed"}
    assert "GET" in response.headers["allow"]


def test_crash_uses_the_shared_shape_and_hides_details() -> None:
    response = client.get("/crash")

    assert response.status_code == 500
    assert response.json() == {"code": "INTERNAL_ERROR", "message": "Something went wrong."}
