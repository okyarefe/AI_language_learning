"""Generate one story from the terminal. This calls the real AI, so it costs a little money.

uv run python -m app.generation --new fi --known en --level A1 --topic PastTense \
    --title "A day in Oulu" --description "Two friends visit the market."
"""

import argparse
import io
import logging
import sys

from pydantic import ValidationError

from app.config import get_settings
from app.generation.factory import create_story_generator
from app.generation.generator import (
    GeneratedStory,
    InvalidStoryError,
    StoryGenerator,
    generate_story,
)
from app.generation.quiz import mix_answers
from app.generation.schemas import GrammarTopic, Language, Level, StoryLength, StoryRequest


def main() -> None:
    show_logs()
    try:
        request = read_request(sys.argv[1:])
        generator = create_story_generator(get_settings())
        run(generator, request)
    except ValidationError as error:
        problems = [f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()]
        sys.exit("Not valid:\n" + "\n".join(problems))
    except (ValueError, InvalidStoryError) as error:
        sys.exit(str(error))


def read_request(arguments: list[str]) -> StoryRequest:
    """Turn what you typed in the terminal into a StoryRequest."""
    parser = argparse.ArgumentParser(prog="python -m app.generation")
    parser.add_argument("--new", required=True, choices=list(Language), help="language to learn")
    parser.add_argument("--known", required=True, choices=list(Language), help="for translations")
    parser.add_argument("--level", required=True, choices=list(Level))
    parser.add_argument("--length", default=StoryLength.SHORT, choices=list(StoryLength))
    parser.add_argument("--topic", required=True, choices=list(GrammarTopic))
    parser.add_argument("--title", required=True)
    parser.add_argument("--description", required=True)
    typed = parser.parse_args(arguments)

    return StoryRequest(
        new_language=typed.new,
        known_language=typed.known,
        level=typed.level,
        length=typed.length,
        grammar_topic=typed.topic,
        title=typed.title,
        description=typed.description,
    )


def run(generator: StoryGenerator, request: StoryRequest) -> None:
    result = generate_story(generator, request)
    print_story(result)


def print_story(result: GeneratedStory) -> None:
    story = result.story
    print(f"\n{story.title}\n{story.title_translation}")

    for paragraph in story.paragraphs:
        print()
        for sentence in paragraph.sentences:
            print(f"{sentence.text}\n    {sentence.translation}")

    print("\nQUIZ")
    for number, question in enumerate(map(mix_answers, story.quiz), start=1):
        print(f"\n{number}. {question.question}")
        for index, option in enumerate(question.options):
            mark = "*" if index == question.correct_option_index else " "
            print(f"  {mark} {option}")

    print(f"\nCost: ${result.cost_usd:.5f}")


def show_logs() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s: %(message)s")
    logging.getLogger("app").setLevel(logging.INFO)
    # The Windows terminal cannot always print letters like ş or ğ without this.
    if isinstance(sys.stdout, io.TextIOWrapper):
        sys.stdout.reconfigure(encoding="utf-8")


if __name__ == "__main__":
    main()
