import logging
from typing import Annotated, Any

from fastapi import Depends, FastAPI
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.auth.routes import router as auth_router
from app.billing.routes import router as billing_router
from app.config import get_settings
from app.credits.routes import router as credits_router
from app.db.session import get_session
from app.errors import ApiError, ErrorCode, error_responses, register_error_handlers
from app.stories.routes import router as stories_router

logger = logging.getLogger(__name__)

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
        for name in ("HTTPValidationError", "ValidationError"):
            schema["components"]["schemas"].pop(name, None)
        return schema


app = TwoTalesApi(title="TwoTales API", responses=error_responses(ErrorCode.INTERNAL_ERROR))
register_error_handlers(app)
app.include_router(auth_router)
app.include_router(credits_router)
app.include_router(stories_router)
app.include_router(billing_router)


@app.get("/health", tags=["health"], responses=error_responses(ErrorCode.SERVICE_UNAVAILABLE))
def health(session: Annotated[Session, Depends(get_session)]) -> dict[str, str]:
    """Return 200 only if the database is reachable."""
    try:
        session.execute(text("SELECT 1"))
    except SQLAlchemyError as error:
        logger.warning("Health check failed: %s", type(error).__name__)
        raise ApiError(ErrorCode.SERVICE_UNAVAILABLE) from error
    return {"status": "ok"}
