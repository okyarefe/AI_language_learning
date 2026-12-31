"""Tests the terminal command with a pretend AI, so it costs nothing."""

import sys

import pytest

from app.generation.__main__ import main, read_request, run
from app.generation.schemas import Language, StoryLength
from tests.test_generator import GOOD, REQUEST, FakeGenerator

COMMAND = [
    *("--new", "fi", "--known", "en", "--level", "A1", "--topic", "PastTense"),
    *("--title", "A day in Oulu", "--description", "Two friends visit the market."),
]


def test_command_becomes_a_story_request() -> None:
    request = read_request(COMMAND)

    assert request == REQUEST
    assert request.new_language == Language.FINNISH
    assert request.length == StoryLength.SHORT  # used when --length is not given


def test_story_quiz_and_cost_are_printed(capsys: pytest.CaptureFixture[str]) -> None:
    run(FakeGenerator(GOOD), REQUEST)

    printed = capsys.readouterr().out
    assert "Päivä Oulussa\nA day in Oulu" in printed
    assert "Minä ostin kalaa.\n    I bought fish." in printed
    assert "5. Mitä minä ostin?" in printed
    assert printed.count("* Kalaa") == 5
    assert "Cost: $0.00100" in printed


def test_unknown_language_is_refused(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        read_request(["--new", "ja", *COMMAND[2:]])

    assert "invalid choice: 'ja'" in capsys.readouterr().err


def test_wrong_input_gives_a_short_message(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "argv", ["app.generation", *COMMAND, "--title", "ab"])

    with pytest.raises(SystemExit, match="title: String should have at least 3 characters"):
        main()
