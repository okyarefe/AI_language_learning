import random
from dataclasses import dataclass

from app.generation.schemas import QuestionOutput


@dataclass
class QuizQuestion:
    """A question that is ready to show, with its 4 answers mixed."""

    question: str
    options: list[str]
    correct_option_index: int


def mix_answers(question: QuestionOutput) -> QuizQuestion:
    """Put the correct answer in a random place, and remember where it is."""
    options = [question.correct_answer, *question.wrong_answers]
    random.shuffle(options)
    return QuizQuestion(
        question=question.question,
        options=options,
        correct_option_index=options.index(question.correct_answer),
    )
