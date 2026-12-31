from app.generation.generator import GeneratedStory
from app.generation.quiz import mix_answers
from app.schemas import ApiResponse


class SentenceResponse(ApiResponse):
    index: int
    text: str
    translation: str


class ParagraphResponse(ApiResponse):
    index: int
    sentences: list[SentenceResponse]


class QuestionResponse(ApiResponse):
    index: int
    question: str
    options: list[str]
    correct_option_index: int


class StoryResponse(ApiResponse):
    """What the client gets back."""

    title: str
    title_translation: str
    paragraphs: list[ParagraphResponse]
    quiz: list[QuestionResponse]
    cost_usd: float


def to_response(result: GeneratedStory) -> StoryResponse:
    """Turn the AI's story into our answer: number everything and mix the quiz answers."""
    story = result.story
    return StoryResponse(
        title=story.title,
        title_translation=story.title_translation,
        paragraphs=[
            ParagraphResponse(
                index=paragraph_index,
                sentences=[
                    SentenceResponse(
                        index=index, text=sentence.text, translation=sentence.translation
                    )
                    for index, sentence in enumerate(paragraph.sentences)
                ],
            )
            for paragraph_index, paragraph in enumerate(story.paragraphs)
        ],
        quiz=[
            QuestionResponse(
                index=index,
                question=question.question,
                options=question.options,
                correct_option_index=question.correct_option_index,
            )
            for index, question in enumerate(map(mix_answers, story.quiz))
        ],
        cost_usd=result.cost_usd,
    )
