from typing import Annotated, Any

import pytest
from fastapi.testclient import TestClient
from pydantic import StringConstraints

from app.errors import ERRORS, ApiError, ErrorCode, error_responses, register_error_handlers
from app.main import TwoTalesApi
from app.main import app as real_app
from app.schemas import ApiModel, ApiResponse

# A small app with test-only endpoints, so these rules are tested without real ones.
app = TwoTalesApi()
register_error_handlers(app)


class ItemRequest(ApiModel):
    item_title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=9)]


class ItemResponse(ApiResponse):
    item_title: str


@app.post("/items", responses=error_responses(ErrorCode.INVALID_INPUT))
def create_item(item: ItemRequest) -> ItemResponse:
    return ItemResponse(item_title=item.item_title)


@app.get("/items/{item_id}")
def get_item(item_id: int) -> None:
    raise ApiError(ErrorCode.NOT_FOUND, f"Item {item_id} does not exist.")


@app.post("/unsafe", responses=error_responses(ErrorCode.UNSAFE_TOPIC))
def unsafe(item: ItemRequest) -> None:
    raise ApiError(ErrorCode.UNSAFE_TOPIC)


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
        ("SERVICE_UNAVAILABLE", 503),
    ],
)
def test_every_code_has_its_status_and_the_shared_shape(code: str, status: int) -> None:
    response = client.get(f"/errors/{code}")

    assert response.status_code == status
    assert response.json() == {"code": code, "message": ERRORS[ErrorCode(code)][1]}


def test_error_can_have_its_own_message() -> None:
    assert client.get("/items/7").json() == {
        "code": "NOT_FOUND",
        "message": "Item 7 does not exist.",
    }


def test_json_is_camel_case() -> None:
    response = client.post("/items", json={"itemTitle": "  abc  "})

    assert response.status_code == 200
    assert response.json() == {"itemTitle": "abc"}


@pytest.mark.parametrize("body", [{}, {"item_title": "abc"}, {"itemTitle": None}, []])
def test_invalid_body_returns_400(body: Any) -> None:
    response = client.post("/items", json=body)

    assert response.status_code == 400
    assert set(response.json()) == {"code", "message"}
    assert response.json()["code"] == "INVALID_INPUT"


def test_validation_error_names_the_field_but_does_not_repeat_the_value() -> None:
    response = client.post("/items", json={"itemTitle": "private text"})

    assert response.status_code == 400
    assert response.json()["message"].startswith("itemTitle: ")
    assert "private text" not in response.text


def test_malformed_json_returns_400() -> None:
    response = client.post(
        "/items", content="{not json", headers={"Content-Type": "application/json"}
    )

    assert response.status_code == 400
    assert response.json() == {"code": "INVALID_INPUT", "message": "JSON decode error"}


def test_invalid_path_value_returns_400() -> None:
    response = client.get("/items/abc")

    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_INPUT"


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


def test_openapi_replaces_the_default_422_with_the_shared_shape() -> None:
    schema = app.openapi()
    shared = {"$ref": "#/components/schemas/ErrorResponse"}

    items = schema["paths"]["/items"]["post"]["responses"]
    assert set(items) == {"200", "400"}
    assert items["400"]["content"]["application/json"]["schema"] == shared
    # A 422 that an endpoint documents itself is kept.
    unsafe_topic = schema["paths"]["/unsafe"]["post"]["responses"]["422"]
    assert unsafe_topic["content"]["application/json"]["schema"] == shared
    assert "HTTPValidationError" not in schema["components"]["schemas"]


def test_health_documents_its_errors() -> None:
    health = real_app.openapi()["paths"]["/health"]["get"]

    assert set(health["responses"]) == {"200", "500", "503"}


def test_real_app_uses_the_shared_shape() -> None:
    response = TestClient(real_app).get("/unknown")

    assert response.status_code == 404
    assert response.json() == {"code": "NOT_FOUND", "message": "Not Found"}
