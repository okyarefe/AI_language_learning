import logging
from dataclasses import dataclass
from typing import Protocol

from pydantic import ValidationError

from app.generation.prompt import SENTENCE_COUNT
from app.generation.schemas import StoryOutput, StoryRequest

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2
# The AI does not count exactly, so a story may be a little shorter than we asked for.
SHORTEST_ALLOWED = 0.75


@dataclass
class AiAnswer:
    """What the AI sent back, not checked yet."""

    text: str  # JSON
    cost_usd: float


@dataclass
class GeneratedStory:
    """A story that passed all checks."""

    story: StoryOutput
    cost_usd: float


class StoryGenerator(Protocol):
    """What every AI provider must be able to do. This is an interface, so it has no code."""

    def generate(self, request: StoryRequest) -> AiAnswer: ...


class InvalidStoryError(Exception):
    """The AI did not write a story we can use."""


def generate_story(generator: StoryGenerator, request: StoryRequest) -> GeneratedStory:
    """Ask the AI for a story and check it. If it is not good enough, try once more."""
    total_cost = 0.0

    for attempt in range(1, MAX_ATTEMPTS + 1):
        answer = generator.generate(request)
        total_cost += answer.cost_usd

        try:
            story = StoryOutput.model_validate_json(answer.text)
        except ValidationError as error:
            # Log only where the problem is. The full error contains the story text.
            places = [".".join(map(str, item["loc"])) or "JSON" for item in error.errors()]
            logger.warning("Attempt %d is invalid: %s", attempt, ", ".join(places))
            continue

        if not is_long_enough(story, request):
            logger.warning("Attempt %d is too short", attempt)
            continue

        return GeneratedStory(story=story, cost_usd=total_cost)

    raise InvalidStoryError("The AI did not write a valid story")


def is_long_enough(story: StoryOutput, request: StoryRequest) -> bool:
    """Checked here and not in StoryOutput, because it depends on what the user asked for."""
    count = sum(len(paragraph.sentences) for paragraph in story.paragraphs)
    return count >= SENTENCE_COUNT[request.length] * SHORTEST_ALLOWED
