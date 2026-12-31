from enum import StrEnum
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.schemas import ApiModel


class Language(StrEnum):
    TURKISH = "tr"
    FINNISH = "fi"
    SPANISH = "es"
    ENGLISH = "en"


class Level(StrEnum):
    A1 = "A1"
    A2 = "A2"
    B1 = "B1"
    B2 = "B2"
    C1 = "C1"
    C2 = "C2"


class StoryLength(StrEnum):
    SHORT = "short"
    MEDIUM = "medium"
    LONG = "long"


class GrammarTopic(StrEnum):
    PRESENT_TENSE = "PresentTense"
    PAST_TENSE = "PastTense"
    FUTURE_TENSE = "FutureTense"
    ADJECTIVES = "Adjectives"
    ADVERBS = "Adverbs"
    PREPOSITIONS = "Prepositions"
    PRONOUNS = "Pronouns"
    MODAL_VERBS = "ModalVerbs"
    PASSIVE_VOICE = "PassiveVoice"
    CONDITIONALS = "Conditionals"


class StoryRequest(ApiModel):
    """What the client sends us: the input DTO. JSON uses camelCase, such as newLanguage."""

    # Our own code may also use the Python names, such as new_language.
    model_config = ConfigDict(validate_by_name=True, validate_by_alias=True)

    new_language: Language  # the one the user is learning
    known_language: Language  # the one the user already knows
    level: Level
    length: StoryLength
    grammar_topic: GrammarTopic
    # Spaces at the start and end are removed before the length is checked.
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=60)]
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)
    ]

    @model_validator(mode="after")
    def languages_must_differ(self) -> Self:
        if self.new_language == self.known_language:
            raise ValueError("The two languages must be different")
        return self


# The classes below are the shape the AI must answer in. Pydantic checks every rule in them.
# text = in the new language, translation = the same sentence in the known language.

NonEmptyText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class AiModel(BaseModel):
    """Base for the AI's answer. OpenAI requires that extra fields are forbidden."""

    model_config = ConfigDict(extra="forbid")


class SentencePair(AiModel):
    text: NonEmptyText
    translation: NonEmptyText


class Paragraph(AiModel):
    sentences: list[SentencePair] = Field(min_length=1)


class QuestionOutput(AiModel):
    question: NonEmptyText
    correct_answer: NonEmptyText
    wrong_answers: list[NonEmptyText] = Field(min_length=3, max_length=3)

    @model_validator(mode="after")
    def answers_must_differ(self) -> Self:
        answers = [self.correct_answer, *self.wrong_answers]
        if len({answer.casefold() for answer in answers}) != len(answers):
            raise ValueError("The answers must be different")
        return self


class StoryOutput(AiModel):
    title: NonEmptyText
    title_translation: NonEmptyText
    paragraphs: list[Paragraph]
    # Last on purpose: the AI writes in this order, so the quiz is based on the finished story.
    quiz: list[QuestionOutput] = Field(min_length=5, max_length=5)
