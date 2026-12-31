import pytest
from pydantic import ValidationError

from app.config import Settings


def test_database_url_is_required(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DATABASE_URL")

    with pytest.raises(ValidationError, match="database_url"):
        Settings(_env_file=None)


def test_settings_do_not_print_the_database_url(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://user:example-pw@localhost/db")

    assert "example-pw" not in repr(Settings(_env_file=None))


def test_story_model_can_be_changed_without_changing_code(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORY_MODEL", "another-model")

    assert Settings(_env_file=None).story_model == "another-model"


def test_unknown_story_provider_is_rejected(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STORY_PROVIDER", "opnai")

    with pytest.raises(ValidationError, match="story_provider"):
        Settings(_env_file=None)


def test_settings_do_not_print_the_openai_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "example-key")

    assert "example-key" not in repr(Settings(_env_file=None))
