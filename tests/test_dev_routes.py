"""Tests the development route with a pretend AI, so it costs nothing."""

from typing import Any

from fastapi.testclient import TestClient

from app.config import Settings
from app.errors import register_error_handlers
from app.main import TwoTalesApi
from app.stories.dev_routes import get_story_generator, router
from tests.test_generator import FOUR_QUESTIONS, GOOD, FakeGenerator

BODY = {
    "newLanguage": "fi",
    "knownLanguage": "en",
    "level": "A1",
    "length": "short",
    "grammarTopic": "PastTense",
    "title": "A day in Oulu",
    "description": "Two friends visit the market.",
}


def send(generator: FakeGenerator, body: dict[str, Any]) -> Any:
    """Send a request to the route, with the fake in the place of OpenAI."""
    app = TwoTalesApi()
    register_error_handlers(app)
    app.include_router(router)
    app.dependency_overrides[get_story_generator] = lambda: generator
    return TestClient(app).post("/dev/stories/generate", json=body)


def test_client_gets_the_story_and_quiz() -> None:
    response = send(FakeGenerator(GOOD), BODY)

    assert response.status_code == 200
    story = response.json()
    assert story["titleTranslation"] == "A day in Oulu"
    sentences = story["paragraphs"][0]["sentences"]
    assert [sentence["index"] for sentence in sentences] == list(range(20))
    assert sentences[0] == {
        "index": 0,
        "text": "Minä ostin kalaa.",
        "translation": "I bought fish.",
    }
    assert [question["index"] for question in story["quiz"]] == [0, 1, 2, 3, 4]
    for question in story["quiz"]:
        assert question["options"][question["correctOptionIndex"]] == "Kalaa"


def test_wrong_language_gives_400_and_the_ai_is_not_called() -> None:
    generator = FakeGenerator(GOOD)

    response = send(generator, BODY | {"newLanguage": "ja"})

    assert response.status_code == 400
    assert response.json()["message"] == "newLanguage: Input should be 'tr', 'fi', 'es' or 'en'"
    assert generator.calls == 0


def test_two_bad_stories_give_our_error() -> None:
    response = send(FakeGenerator(FOUR_QUESTIONS, FOUR_QUESTIONS), BODY)

    assert response.status_code == 500
    assert response.json() == {
        "code": "INTERNAL_ERROR",
        "message": "The story could not be written.",
    }


def test_dev_routes_are_off_by_default() -> None:
    assert Settings(_env_file=None).dev_routes is False
