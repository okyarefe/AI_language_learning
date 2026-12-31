import logging
from typing import Any, Literal

from fastapi import FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.db.session import SessionDep
from app.errors import ApiError, ErrorCode, error_responses, register_error_handlers
from app.logs import show_logs
from app.schemas import ApiResponse
from app.stories.dev_routes import router as dev_router

logger = logging.getLogger(__name__)

show_logs()

# Fail at startup, not on the first request, when a required setting is missing.
get_settings()


class TwoTalesApi(FastAPI):
    def openapi(self) -> dict[str, Any]:
        """Remove FastAPI's default 422 response: invalid input returns 400 here."""
        schema = super().openapi()
        for path in schema["paths"].values():
            for operation in path.values():
                if "HTTPValidationError" in str(operation["responses"].get("422")):
                    del operation["responses"]["422"]
        models = schema.get("components", {}).get("schemas", {})
        for name in ("HTTPValidationError", "ValidationError"):
            models.pop(name, None)
        return schema


app = TwoTalesApi(title="TwoTales API", responses=error_responses(ErrorCode.INTERNAL_ERROR))
register_error_handlers(app)
if get_settings().dev_routes:
    app.include_router(dev_router)


class Health(ApiResponse):
    status: Literal["ok"]


@app.get("/health", tags=["health"], responses=error_responses(ErrorCode.SERVICE_UNAVAILABLE))
def health(session: SessionDep) -> Health:
    """Return 200 only if the database is reachable."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.warning("Health check failed: %s", type(error).__name__)
        raise ApiError(ErrorCode.SERVICE_UNAVAILABLE) from error
    return Health(status="ok")
