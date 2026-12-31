from pathlib import Path

from alembic import command
from alembic.config import Config
from sqlalchemy import inspect

from app.db.session import get_engine
from tests.conftest import UseDatabase

ALEMBIC_INI = Path(__file__).parent.parent / "alembic.ini"


def test_migrations_apply_and_match_the_models(
    postgres_url: str, use_database: UseDatabase
) -> None:
    use_database(postgres_url)
    config = Config(ALEMBIC_INI)

    command.upgrade(config, "head")

    assert inspect(get_engine()).has_table("alembic_version")
    command.check(config)  # raises if a model change has no migration
