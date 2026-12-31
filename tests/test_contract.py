"""Checks the public API contract: the endpoints, their errors and the request rules."""

from typing import Any
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

VALID_REQUEST = {
    "learningLanguage": "fi",
    "translationLanguage": "en",
    "level": "A1",
    "grammarTopic": "PastTense",
    "title": "A day in Oulu",
    "description": "Two friends visit the market.",
}

# Success and error statuses of every endpoint. 501 disappears as endpoints are built.
ENDPOINTS = {
    ("get", "/health"): {"200", "500", "503"},
    ("get", "/me/usage"): {"200", "401", "429", "500", "501"},
    ("delete", "/me"): {"204", "401", "429", "500", "501"},
    ("post", "/stories/generate"): {
        *("202", "400", "401", "402", "403", "422", "429", "500", "501"),
    },
    ("get", "/stories/generations/{generation_id}"): {
        *("200", "400", "401", "404", "429", "500", "501"),
    },
    ("post", "/webhooks/revenuecat"): {"200", "401", "500", "501"},
}


def generate(body: Any = VALID_REQUEST, key: str | None = "key-1") -> Any:
    headers = {} if key is None else {"Idempotency-Key": key}
    return client.post("/stories/generate", json=body, headers=headers)


def test_openapi_documents_every_endpoint_and_status() -> None:
    documented = {
        (method, path): set(operation["responses"])
        for path, operations in app.openapi()["paths"].items()
        for method, operation in operations.items()
    }

    assert documented == ENDPOINTS


def test_openapi_uses_the_shared_error_shape_for_every_error() -> None:
    schema = app.openapi()

    for operations in schema["paths"].values():
        for operation in operations.values():
            for status, response in operation["responses"].items():
                if int(status) >= 400:
                    assert response["content"]["application/json"]["schema"] == {
                        "$ref": "#/components/schemas/ErrorResponse"
                    }
    assert set(schema["components"]["schemas"]["ErrorResponse"]["properties"]) == {
        "code",
        "message",
    }
    assert "HTTPValidationError" not in schema["components"]["schemas"]


def test_openapi_explains_source_and_target() -> None:
    schemas = app.openapi()["components"]["schemas"]

    pair = schemas["SentencePair"]["properties"]
    assert pair["source"]["description"] == "Sentence in the language being learned."
    assert pair["target"]["description"] == "Translation of `source`."
    story = schemas["Story"]["properties"]
    assert story["sourceLanguage"]["description"] == "The language being learned."
    assert story["targetLanguage"]["description"] == "The language of the translation."


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("GET", "/me/usage"),
        ("DELETE", "/me"),
        ("GET", f"/stories/generations/{uuid4()}"),
        ("POST", "/webhooks/revenuecat"),
    ],
)
def test_planned_endpoints_return_501(method: str, path: str) -> None:
    response = client.request(method, path)

    assert response.status_code == 501
    assert response.json()["code"] == "NOT_IMPLEMENTED"


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"title": "  abc  "},
        {"title": "a" * 60},
        {"title": " " + "a" * 60 + " "},
        {"description": "a" * 10},
        {"description": "a" * 500},
    ],
)
def test_valid_generate_request_is_accepted(change: dict[str, str]) -> None:
    # 501 means the request passed validation and reached the endpoint.
    assert generate(VALID_REQUEST | change).status_code == 501


@pytest.mark.parametrize(
    ("change", "field"),
    [
        ({"learningLanguage": "de"}, "learningLanguage"),
        ({"translationLanguage": "fi"}, "translationLanguage must differ"),
        ({"level": "A3"}, "level"),
        ({"grammarTopic": "Nouns"}, "grammarTopic"),
        ({"title": " ab "}, "title"),
        ({"title": "a" * 61}, "title"),
        ({"description": " " + "a" * 9 + " "}, "description"),
        ({"description": "a" * 501}, "description"),
        ({"title": None}, "title"),
    ],
)
def test_invalid_field_returns_400_and_names_the_field(
    change: dict[str, str | None], field: str
) -> None:
    response = generate(VALID_REQUEST | change)

    assert response.status_code == 400
    assert set(response.json()) == {"code", "message"}
    assert response.json()["code"] == "INVALID_INPUT"
    assert field in response.json()["message"]


def test_snake_case_request_is_rejected() -> None:
    body = {k: v for k, v in VALID_REQUEST.items() if k != "grammarTopic"}

    assert generate(body | {"grammar_topic": "PastTense"}).status_code == 400


def test_validation_error_does_not_repeat_the_user_text() -> None:
    response = generate(VALID_REQUEST | {"title": "private text " * 10})

    assert response.status_code == 400
    assert "private text" not in response.text


@pytest.mark.parametrize("key", [None, "", "k" * 256])
def test_bad_idempotency_key_returns_400(key: str | None) -> None:
    response = generate(key=key)

    assert response.status_code == 400
    assert "idempotency-key" in response.json()["message"].lower()


def test_malformed_json_returns_400() -> None:
    response = client.post(
        "/stories/generate",
        content="{not json",
        headers={"Idempotency-Key": "key-1", "Content-Type": "application/json"},
    )

    assert response.status_code == 400
    assert response.json() == {"code": "INVALID_INPUT", "message": "JSON decode error"}


def test_malformed_generation_id_returns_400() -> None:
    response = client.get("/stories/generations/not-a-uuid")

    assert response.status_code == 400
    assert response.json()["code"] == "INVALID_INPUT"
