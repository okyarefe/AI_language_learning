from app.generation.quiz import mix_answers
from app.generation.schemas import QuestionOutput

QUESTION = QuestionOutput(
    question="Mitä minä ostin?",
    correct_answer="Kalaa",
    wrong_answers=["Leipää", "Maitoa", "Kahvia"],
)


def test_all_answers_are_there_and_the_index_points_to_the_correct_one() -> None:
    for _ in range(50):
        mixed = mix_answers(QUESTION)

        assert sorted(mixed.options) == ["Kahvia", "Kalaa", "Leipää", "Maitoa"]
        assert mixed.options[mixed.correct_option_index] == "Kalaa"


def test_correct_answer_is_not_always_in_the_same_place() -> None:
    places = {mix_answers(QUESTION).correct_option_index for _ in range(200)}

    assert places == {0, 1, 2, 3}
