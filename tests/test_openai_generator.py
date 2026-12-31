"""Uses a pretend OpenAI server, so these tests cost nothing."""

import json
from typing import Any

import httpx2
import pytest
from openai import OpenAI

from app.config import Settings
from app.generation.factory import create_story_generator
from app.generation.openai_generator import OpenAIStoryGenerator
from app.generation.schemas import StoryOutput
from tests.test_generator import REQUEST

OPENAI_ANSWER = {
    "id": "resp_1",
    "object": "response",
    "created_at": 0,
    "model": "gpt-6-luna",
    "status": "completed",
    "output": [
        {
            "id": "msg_1",
            "type": "message",
            "role": "assistant",
            "status": "completed",
            "content": [{"type": "output_text", "text": "the story", "annotations": []}],
        }
    ],
    "usage": {
        "input_tokens": 1_000,
        "input_tokens_details": {"cached_tokens": 0, "cache_write_tokens": 0},
        "output_tokens": 2_000,
        "output_tokens_details": {"reasoning_tokens": 0},
        "total_tokens": 3_000,
    },
}


class PretendOpenAI:
    """Saves what we send, and always sends back OPENAI_ANSWER."""

    def __init__(self) -> None:
        self.received: dict[str, Any] = {}
        http_client = httpx2.Client(transport=httpx2.MockTransport(self.answer))
        self.client = OpenAI(api_key="example-key", http_client=http_client)

    def answer(self, http_request: httpx2.Request) -> httpx2.Response:
        self.received = json.loads(http_request.content)
        return httpx2.Response(200, json=OPENAI_ANSWER)


def test_answer_contains_the_text_and_the_cost() -> None:
    generator = OpenAIStoryGenerator(PretendOpenAI().client, "gpt-6-luna", max_cost_usd=0.01)

    answer = generator.generate(REQUEST)

    assert answer.text == "the story"
    # 1,000 input tokens cost $0.0001 and 2,000 output tokens cost $0.001.
    assert answer.cost_usd == pytest.approx(0.0011)


def test_we_send_the_model_the_shape_and_the_user_text() -> None:
    openai = PretendOpenAI()

    OpenAIStoryGenerator(openai.client, "gpt-6-luna", max_cost_usd=0.01).generate(REQUEST)

    assert openai.received["model"] == "gpt-6-luna"
    assert openai.received["text"]["format"]["schema"] == StoryOutput.model_json_schema()
    assert "learning Finnish" in openai.received["instructions"]
    assert "A day in Oulu" not in openai.received["instructions"]
    assert "A day in Oulu" in openai.received["input"]


def test_two_attempts_never_cost_more_than_the_limit() -> None:
    generator = OpenAIStoryGenerator(PretendOpenAI().client, "gpt-6-luna", max_cost_usd=0.01)

    assert 2 * generator.cost(2_000, generator.max_output_tokens) <= 0.01


def test_model_without_a_price_is_rejected() -> None:
    with pytest.raises(ValueError, match="Add the price of new-model"):
        OpenAIStoryGenerator(PretendOpenAI().client, "new-model", max_cost_usd=0.01)


def test_log_has_the_cost_but_no_text(caplog: pytest.LogCaptureFixture) -> None:
    caplog.set_level("INFO")

    OpenAIStoryGenerator(PretendOpenAI().client, "gpt-6-luna", max_cost_usd=0.01).generate(REQUEST)

    assert "cost_usd=0.00110" in caplog.text
    assert "the story" not in caplog.text
    assert "A day in Oulu" not in caplog.text


def test_settings_choose_the_provider_and_model(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "example-key")
    monkeypatch.setenv("STORY_MODEL", "gpt-5.4-mini")

    generator = create_story_generator(Settings(_env_file=None))

    assert isinstance(generator, OpenAIStoryGenerator)
    assert generator.model == "gpt-5.4-mini"


def test_missing_key_gives_a_clear_error(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)

    with pytest.raises(ValueError, match="OPENAI_API_KEY is missing"):
        create_story_generator(Settings(_env_file=None))
