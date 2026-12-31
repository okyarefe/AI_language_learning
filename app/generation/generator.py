import logging
from dataclasses import dataclass
from typing import Protocol

from app.generation.prompt import SENTENCE_COUNT
from app.generation.schemas import StoryOutput, StoryRequest

logger = logging.getLogger(__name__)

QUESTION_COUNT = 5
WRONG_ANSWER_COUNT = 3
MAX_ATTEMPTS = 2
# The AI does not count exactly, so a story may be a little shorter than we asked for.
SHORTEST_ALLOWED = 0.75


@dataclass
class GeneratedStory:
    story: StoryOutput
    cost_usd: float


class StoryGenerator(Protocol):
    """What every AI provider must be able to do."""

    def generate(self, request: StoryRequest) -> GeneratedStory: ...


class InvalidStoryError(Exception):
    """The AI's answer cannot be used."""


def generate_story(generator: StoryGenerator, request: StoryRequest) -> GeneratedStory:
    """Ask for a story and check it. If it is not good enough, try once more."""
    total_cost = 0.0

    for attempt in range(1, MAX_ATTEMPTS + 1):
        result = generator.generate(request)
        total_cost += result.cost_usd

        problems = find_problems(result.story, request)
        if not problems:
            return GeneratedStory(story=result.story, cost_usd=total_cost)
        logger.warning("Story attempt %d was invalid: %s", attempt, "; ".join(problems))

    raise InvalidStoryError("The AI did not write a valid story")


def find_problems(story: StoryOutput, request: StoryRequest) -> list[str]:
    """Return what is wrong with the story, without repeating its text. Empty means it is fine."""
    problems = []

    if is_empty(story.title) or is_empty(story.title_translation):
        problems.append("a title is empty")

    sentences = [sentence for paragraph in story.paragraphs for sentence in paragraph.sentences]
    if len(sentences) < SENTENCE_COUNT[request.length] * SHORTEST_ALLOWED:
        problems.append(f"only {len(sentences)} sentences")
    if any(not paragraph.sentences for paragraph in story.paragraphs):
        problems.append("a paragraph is empty")
    if any(is_empty(sentence.text) or is_empty(sentence.translation) for sentence in sentences):
        problems.append("a sentence or its translation is empty")

    if len(story.quiz) != QUESTION_COUNT:
        problems.append(f"{len(story.quiz)} questions instead of {QUESTION_COUNT}")
    for number, question in enumerate(story.quiz, start=1):
        answers = [question.correct_answer, *question.wrong_answers]
        if is_empty(question.question) or any(is_empty(answer) for answer in answers):
            problems.append(f"question {number} has empty text")
        if len(question.wrong_answers) != WRONG_ANSWER_COUNT:
            problems.append(f"question {number} has {len(question.wrong_answers)} wrong answers")
        if len({answer.strip().casefold() for answer in answers}) != len(answers):
            problems.append(f"question {number} has the same answer twice")

    return problems


def is_empty(text: str) -> bool:
    return not text.strip()
