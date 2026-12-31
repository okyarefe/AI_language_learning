import os
from collections.abc import Callable, Iterator

import pytest
from testcontainers.community.postgres import PostgresContainer

from app.config import get_settings
from app.db.session import get_engine

# app.main checks its settings on import. Nothing listens on this port, so a test
# that forgets to choose a database can never reach a real one.
UNREACHABLE_DATABASE_URL = "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none"
os.environ["DATABASE_URL"] = UNREACHABLE_DATABASE_URL

UseDatabase = Callable[[str], None]


@pytest.fixture(scope="session")
def postgres_url() -> Iterator[str]:
    """Start one real PostgreSQL for the whole test run. Same version as compose.yaml."""
    with PostgresContainer("postgres:19-alpine", driver="psycopg") as postgres:
        yield postgres.get_connection_url()


@pytest.fixture
def use_database(monkeypatch: pytest.MonkeyPatch) -> Iterator[UseDatabase]:
    """Point the app at a database URL for one test."""

    def use(url: str) -> None:
        monkeypatch.setenv("DATABASE_URL", url)
        get_settings.cache_clear()
        get_engine.cache_clear()

    yield use
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_settings.cache_clear()
    get_engine.cache_clear()
