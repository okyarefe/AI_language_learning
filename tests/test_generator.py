import json
from collections.abc import Callable
from typing import Any

import pytest
from pydantic import ValidationError

from app.generation.generator import AiAnswer, InvalidStoryError, generate_story
from app.generation.schemas import StoryOutput, StoryRequest

REQUEST = StoryRequest.model_validate(
    {
        "new_language": "fi",
        "known_language": "en",
        "level": "A1",
        "length": "short",
        "grammar_topic": "PastTense",
        "title": "A day in Oulu",
        "description": "Two friends visit the market.",
    }
)


def make_story(sentences: int = 20) -> dict[str, Any]:
    """A correct answer from the AI, before it becomes a StoryOutput."""
    return {
        "title": "Päivä Oulussa",
        "title_translation": "A day in Oulu",
        "paragraphs": [
            {
                "sentences": [
                    {"text": "Minä ostin kalaa.", "translation": "I bought fish."}
                    for _ in range(sentences)
                ]
            }
        ],
        "quiz": [
            {
                "question": "Mitä minä ostin?",
                "correct_answer": "Kalaa",
                "wrong_answers": ["Leipää", "Maitoa", "Kahvia"],
            }
            for _ in range(5)
        ],
    }


# Part 1: does StoryOutput catch every mistake?


def test_correct_story_is_accepted() -> None:
    assert StoryOutput.model_validate(make_story()).title == "Päivä Oulussa"


def empty_title(story: dict[str, Any]) -> None:
    story["title"] = ""


def empty_translation(story: dict[str, Any]) -> None:
    story["paragraphs"][0]["sentences"][0]["translation"] = " "


def empty_paragraph(story: dict[str, Any]) -> None:
    story["paragraphs"].append({"sentences": []})


def four_questions(story: dict[str, Any]) -> None:
    story["quiz"].pop()


def two_wrong_answers(story: dict[str, Any]) -> None:
    story["quiz"][1]["wrong_answers"].pop()


def same_answer_twice(story: dict[str, Any]) -> None:
    story["quiz"][1]["wrong_answers"][0] = " kalaa "


@pytest.mark.parametrize(
    ("make_mistake", "place"),
    [
        (empty_title, "title"),
        (empty_translation, "paragraphs.0.sentences.0.translation"),
        (empty_paragraph, "paragraphs.1.sentences"),
        (four_questions, "quiz"),
        (two_wrong_answers, "quiz.1.wrong_answers"),
        (same_answer_twice, "quiz.1"),
    ],
)
def test_mistake_is_rejected(make_mistake: Callable[[dict[str, Any]], None], place: str) -> None:
    story = make_story()
    make_mistake(story)

    with pytest.raises(ValidationError) as caught:
        StoryOutput.model_validate(story)

    assert [".".join(map(str, error["loc"])) for error in caught.value.errors()] == [place]


# Part 2: does generate_story try again when the answer is bad?


class FakeGenerator:
    """Returns prepared answers instead of calling an AI. Every call costs $0.001."""

    def __init__(self, *answers: str) -> None:
        self.answers = list(answers)
        self.calls = 0

    def generate(self, request: StoryRequest) -> AiAnswer:
        self.calls += 1
        return AiAnswer(text=self.answers.pop(0), cost_usd=0.001)


GOOD = json.dumps(make_story())
FOUR_QUESTIONS = json.dumps(make_story() | {"quiz": make_story()["quiz"][:4]})
TOO_SHORT = json.dumps(make_story(sentences=14))
BROKEN_JSON = GOOD[:100]


def test_good_answer_needs_one_call() -> None:
    generator = FakeGenerator(GOOD)

    result = generate_story(generator, REQUEST)

    assert result.story == StoryOutput.model_validate(make_story())
    assert result.cost_usd == pytest.approx(0.001)
    assert generator.calls == 1


@pytest.mark.parametrize("bad_answer", [FOUR_QUESTIONS, TOO_SHORT, BROKEN_JSON, ""])
def test_bad_answer_is_tried_once_more_and_both_calls_are_counted(bad_answer: str) -> None:
    generator = FakeGenerator(bad_answer, GOOD)

    result = generate_story(generator, REQUEST)

    assert result.cost_usd == pytest.approx(0.002)
    assert generator.calls == 2


def test_two_bad_answers_give_an_error() -> None:
    generator = FakeGenerator(FOUR_QUESTIONS, TOO_SHORT, GOOD)

    with pytest.raises(InvalidStoryError):
        generate_story(generator, REQUEST)

    assert generator.calls == 2


def test_story_with_15_of_20_sentences_is_long_enough() -> None:
    generator = FakeGenerator(json.dumps(make_story(sentences=15)))

    generate_story(generator, REQUEST)

    assert generator.calls == 1


def test_log_says_what_is_wrong_without_the_story_text(caplog: pytest.LogCaptureFixture) -> None:
    generate_story(FakeGenerator(FOUR_QUESTIONS, GOOD), REQUEST)

    assert "Attempt 1 is invalid: quiz" in caplog.text
    assert "Mitä minä ostin" not in caplog.text
