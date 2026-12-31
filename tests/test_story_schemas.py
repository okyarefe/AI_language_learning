from collections.abc import Callable
from copy import deepcopy
from typing import Any

import pytest
from pydantic import TypeAdapter, ValidationError

from app.credits.schemas import Usage
from app.stories.schemas import Generation

adapter: TypeAdapter[Generation] = TypeAdapter(Generation)

DONE: dict[str, Any] = {
    "status": "DONE",
    "story": {
        "id": "7f4df1f0-6b1c-4e53-8a43-0f4d6a3f2b11",
        "sourceTitle": "Päivä torilla",
        "targetTitle": "A day at the market",
        "level": "A1",
        "sourceLanguage": "fi",
        "targetLanguage": "en",
        "coverImageUrl": None,
        "paragraphs": [
            {
                "index": p,
                "sentences": [
                    {"index": s, "source": "Minä ostan kalaa.", "target": "I buy fish."}
                    for s in range(2)
                ],
            }
            for p in range(2)
        ],
    },
    "quiz": [
        {
            "index": q,
            "question": "Mitä minä ostan?",
            "options": ["Kalaa", "Leipää", "Maitoa", "Kahvia"],
            "correctOptionIndex": 0,
        }
        for q in range(5)
    ],
}


@pytest.mark.parametrize(
    "body",
    [
        {"status": "PENDING"},
        DONE,
        {"status": "FAILED", "error": {"code": "GENERATION_FAILED", "message": "Try again."}},
    ],
)
def test_generation_json_matches_the_contract(body: dict[str, Any]) -> None:
    generation = adapter.validate_python(body)

    assert adapter.dump_python(generation, mode="json", by_alias=True) == body


def test_usage_json_matches_the_contract() -> None:
    usage = Usage(credits_left=3, is_premium=False)

    assert usage.model_dump(by_alias=True) == {"creditsLeft": 3, "isPremium": False}


BREAK_CONTRACT: dict[str, Callable[[dict[str, Any]], object]] = {
    "paragraph indexes start at 1": lambda d: [
        p.update(index=p["index"] + 1) for p in d["story"]["paragraphs"]
    ],
    "sentence indexes have a gap": lambda d: d["story"]["paragraphs"][0]["sentences"][1].update(
        index=2
    ),
    "sentence has no translation": lambda d: d["story"]["paragraphs"][0]["sentences"][0].pop(
        "target"
    ),
    "story has no paragraphs": lambda d: d["story"]["paragraphs"].clear(),
    "quiz indexes start at 1": lambda d: [q.update(index=q["index"] + 1) for q in d["quiz"]],
    "quiz has 4 questions": lambda d: d["quiz"].pop(),
    "question has 3 options": lambda d: d["quiz"][0]["options"].pop(),
    "correct option does not exist": lambda d: d["quiz"][0].update(correctOptionIndex=4),
}


@pytest.mark.parametrize("change", BREAK_CONTRACT.values(), ids=BREAK_CONTRACT.keys())
def test_wrong_story_or_quiz_is_rejected(change: Callable[[dict[str, Any]], object]) -> None:
    body = deepcopy(DONE)
    change(body)

    with pytest.raises(ValidationError):
        adapter.validate_python(body)
