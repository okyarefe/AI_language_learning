from fastapi import APIRouter, Security

from app.auth.security import firebase_token
from app.credits.schemas import Usage
from app.errors import ApiError, ErrorCode, error_responses

router = APIRouter(tags=["user"], dependencies=[Security(firebase_token)])


@router.get(
    "/me/usage",
    responses=error_responses(
        ErrorCode.INVALID_TOKEN, ErrorCode.RATE_LIMITED, ErrorCode.NOT_IMPLEMENTED
    ),
)
def get_usage() -> Usage:
    """Return the remaining credits and premium status."""
    raise ApiError(ErrorCode.NOT_IMPLEMENTED)
