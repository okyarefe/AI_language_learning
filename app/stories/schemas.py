from collections.abc import Sequence
from enum import StrEnum
from typing import Annotated, Literal, Protocol, Self
from uuid import UUID

from pydantic import AfterValidator, Field, StringConstraints, model_validator

from app.schemas import ApiModel, ApiResponse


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


class GenerateStoryRequest(ApiModel):
    learning_language: Language
    translation_language: Language = Field(description="Must differ from `learningLanguage`.")
    level: Level
    grammar_topic: GrammarTopic
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=60)] = (
        Field(description="Trimmed before its length is checked.")
    )
    description: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=10, max_length=500)
    ] = Field(description="Trimmed before its length is checked.")

    @model_validator(mode="after")
    def languages_must_differ(self) -> Self:
        if self.learning_language == self.translation_language:
            raise ValueError("learningLanguage and translationLanguage must differ")
        return self


class GenerationAccepted(ApiResponse):
    generation_id: UUID


class _Indexed(Protocol):
    index: int


def _indexes_count_from_zero[T: Sequence[_Indexed]](items: T) -> T:
    if [item.index for item in items] != list(range(len(items))):
        raise ValueError("indexes must count up from 0")
    return items


class SentencePair(ApiResponse):
    index: int = Field(ge=0, description="Position in the paragraph, starting at 0.")
    source: str = Field(min_length=1, description="Sentence in the language being learned.")
    target: str = Field(min_length=1, description="Translation of `source`.")


class Paragraph(ApiResponse):
    index: int = Field(ge=0, description="Position in the story, starting at 0.")
    sentences: Annotated[
        list[SentencePair], Field(min_length=1), AfterValidator(_indexes_count_from_zero)
    ]


class Story(ApiResponse):
    id: UUID
    source_title: str = Field(description="Title in the language being learned.")
    target_title: str = Field(description="Translation of `sourceTitle`.")
    level: Level
    source_language: Language = Field(description="The language being learned.")
    target_language: Language = Field(description="The language of the translation.")
    cover_image_url: str | None
    paragraphs: Annotated[
        list[Paragraph], Field(min_length=1), AfterValidator(_indexes_count_from_zero)
    ]


class QuizQuestion(ApiResponse):
    index: int = Field(ge=0, description="Position in the quiz, starting at 0.")
    question: str = Field(min_length=1, description="In the language being learned.")
    options: list[str] = Field(
        min_length=4, max_length=4, description="In the language being learned."
    )
    correct_option_index: int = Field(ge=0, le=3, description="Position in `options`, from 0.")


Quiz = Annotated[
    list[QuizQuestion],
    Field(min_length=5, max_length=5),
    AfterValidator(_indexes_count_from_zero),
]


class GenerationErrorCode(StrEnum):
    GENERATION_FAILED = "GENERATION_FAILED"


class GenerationError(ApiResponse):
    code: GenerationErrorCode
    message: str


class PendingGeneration(ApiResponse):
    status: Literal["PENDING"]


class DoneGeneration(ApiResponse):
    status: Literal["DONE"]
    story: Story
    quiz: Quiz


class FailedGeneration(ApiResponse):
    status: Literal["FAILED"]
    error: GenerationError


Generation = Annotated[
    PendingGeneration | DoneGeneration | FailedGeneration, Field(discriminator="status")
]
