from collections.abc import Callable

import pytest

from app.generation.generator import (
    GeneratedStory,
    InvalidStoryError,
    find_problems,
    generate_story,
)
from app.generation.schemas import (
    Paragraph,
    QuestionOutput,
    SentencePair,
    StoryOutput,
    StoryRequest,
)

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


def make_story() -> StoryOutput:
    """A correct short story: 4 paragraphs of 5 sentences, and 5 questions."""
    return StoryOutput(
        title="Päivä Oulussa",
        title_translation="A day in Oulu",
        paragraphs=[
            Paragraph(
                sentences=[
                    SentencePair(text="Minä ostin kalaa.", translation="I bought fish.")
                    for _ in range(5)
                ]
            )
            for _ in range(4)
        ],
        quiz=[
            QuestionOutput(
                question="Mitä minä ostin?",
                correct_answer="Kalaa",
                wrong_answers=["Leipää", "Maitoa", "Kahvia"],
            )
            for _ in range(5)
        ],
    )


def make_bad_story() -> StoryOutput:
    story = make_story()
    story.quiz.pop()
    return story


class FakeGenerator:
    """Returns prepared stories instead of calling an AI. Every call costs $0.001."""

    def __init__(self, *stories: StoryOutput) -> None:
        self.stories = list(stories)
        self.calls = 0

    def generate(self, request: StoryRequest) -> GeneratedStory:
        self.calls += 1
        return GeneratedStory(story=self.stories.pop(0), cost_usd=0.001)


def test_good_story_is_returned_after_one_call() -> None:
    generator = FakeGenerator(make_story())

    result = generate_story(generator, REQUEST)

    assert result.story == make_story()
    assert result.cost_usd == pytest.approx(0.001)
    assert generator.calls == 1


def test_bad_story_is_tried_once_more_and_both_calls_are_counted() -> None:
    generator = FakeGenerator(make_bad_story(), make_story())

    result = generate_story(generator, REQUEST)

    assert result.story == make_story()
    assert result.cost_usd == pytest.approx(0.002)
    assert generator.calls == 2


def test_two_bad_stories_give_an_error() -> None:
    generator = FakeGenerator(make_bad_story(), make_bad_story(), make_story())

    with pytest.raises(InvalidStoryError):
        generate_story(generator, REQUEST)

    assert generator.calls == 2


def test_good_story_has_no_problems() -> None:
    assert find_problems(make_story(), REQUEST) == []


def remove_translation(story: StoryOutput) -> None:
    story.paragraphs[0].sentences[0].translation = " "


def remove_title(story: StoryOutput) -> None:
    story.title = ""


def remove_two_paragraphs(story: StoryOutput) -> None:
    del story.paragraphs[2:]


def add_empty_paragraph(story: StoryOutput) -> None:
    story.paragraphs.append(Paragraph(sentences=[]))


def remove_question(story: StoryOutput) -> None:
    story.quiz.pop()


def empty_question(story: StoryOutput) -> None:
    story.quiz[1].question = ""


def remove_wrong_answer(story: StoryOutput) -> None:
    story.quiz[1].wrong_answers.pop()


def repeat_correct_answer(story: StoryOutput) -> None:
    story.quiz[1].wrong_answers[0] = " kalaa "


@pytest.mark.parametrize(
    ("damage", "problem"),
    [
        (remove_title, "a title is empty"),
        (remove_two_paragraphs, "only 10 sentences"),
        (add_empty_paragraph, "a paragraph is empty"),
        (remove_translation, "a sentence or its translation is empty"),
        (remove_question, "4 questions instead of 5"),
        (empty_question, "question 2 has empty text"),
        (remove_wrong_answer, "question 2 has 2 wrong answers"),
        (repeat_correct_answer, "question 2 has the same answer twice"),
    ],
)
def test_problem_is_found(damage: Callable[[StoryOutput], None], problem: str) -> None:
    story = make_story()
    damage(story)

    assert find_problems(story, REQUEST) == [problem]


def test_log_does_not_contain_the_story(caplog: pytest.LogCaptureFixture) -> None:
    generate_story(FakeGenerator(make_bad_story(), make_story()), REQUEST)

    assert "4 questions instead of 5" in caplog.text
    assert "Minä ostin kalaa" not in caplog.text
