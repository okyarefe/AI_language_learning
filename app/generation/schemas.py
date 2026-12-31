from enum import StrEnum

from pydantic import BaseModel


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


class StoryRequest(BaseModel):
    """What we ask the AI to write."""

    learning_language: Language
    translation_language: Language
    level: Level
    length: StoryLength
    grammar_topic: GrammarTopic
    title: str
    description: str


# The classes below are the shape the AI must answer in.
# source = the language being learned, target = the translation.


class SentencePair(BaseModel):
    source: str
    target: str


class Paragraph(BaseModel):
    sentences: list[SentencePair]


class QuestionOutput(BaseModel):
    question: str
    correct_answer: str
    wrong_answers: list[str]


class StoryOutput(BaseModel):
    source_title: str
    target_title: str
    paragraphs: list[Paragraph]
    # Last on purpose: the AI writes in this order, so the quiz is based on the finished story.
    quiz: list[QuestionOutput]
