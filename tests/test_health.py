from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import UNREACHABLE_DATABASE_URL, UseDatabase

client = TestClient(app)


def test_health_is_ok_when_database_is_reachable(
    postgres_url: str, use_database: UseDatabase
) -> None:
    use_database(postgres_url)

    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_is_unavailable_when_database_is_down(use_database: UseDatabase) -> None:
    use_database(UNREACHABLE_DATABASE_URL)

    response = client.get("/health")

    assert response.status_code == 503
    assert response.json() == {
        "code": "SERVICE_UNAVAILABLE",
        "message": "The service is temporarily unavailable.",
    }
