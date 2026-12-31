"""Checks which story requests we accept and which we reject."""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.errors import register_error_handlers
from app.generation.schemas import Language, StoryRequest
from app.main import TwoTalesApi

VALID: dict[str, Any] = {
    "new_language": "fi",
    "known_language": "en",
    "level": "A1",
    "length": "short",
    "grammar_topic": "PresentTense",
    "title": "A day in Oulu",
    "description": "Two friends visit the market.",
}


def test_valid_request_is_accepted() -> None:
    request = StoryRequest.model_validate(VALID)

    assert request.new_language == Language.FINNISH
    assert request.known_language == Language.ENGLISH


@pytest.mark.parametrize(
    ("field", "wrong_value"),
    [
        ("new_language", "ja"),
        ("known_language", "ja"),
        ("level", "A9"),
        ("length", "huge"),
        ("grammar_topic", "Nouns"),
    ],
)
def test_value_we_do_not_support_is_rejected(field: str, wrong_value: str) -> None:
    with pytest.raises(ValidationError, match=field):
        StoryRequest.model_validate(VALID | {field: wrong_value})


@pytest.mark.parametrize("field", VALID)
def test_missing_field_is_rejected(field: str) -> None:
    request = {name: value for name, value in VALID.items() if name != field}

    with pytest.raises(ValidationError, match=field):
        StoryRequest.model_validate(request)


# A test-only endpoint. Issue #8 replaces it with the real one.
app = TwoTalesApi()
register_error_handlers(app)


@app.post("/story")
def create_story(request: StoryRequest) -> str:
    return "accepted"


def test_client_gets_400_for_a_language_we_do_not_support() -> None:
    client = TestClient(app)

    assert client.post("/story", json=VALID).status_code == 200

    response = client.post("/story", json=VALID | {"new_language": "ja"})

    assert response.status_code == 400
    assert response.json() == {
        "code": "INVALID_INPUT",
        "message": "new_language: Input should be 'tr', 'fi', 'es' or 'en'",
    }
