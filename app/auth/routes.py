from fastapi import APIRouter, Security, status

from app.auth.security import firebase_token
from app.errors import ApiError, ErrorCode, error_responses

router = APIRouter(tags=["user"], dependencies=[Security(firebase_token)])


@router.delete(
    "/me",
    status_code=status.HTTP_204_NO_CONTENT,
    responses=error_responses(
        ErrorCode.INVALID_TOKEN, ErrorCode.RATE_LIMITED, ErrorCode.NOT_IMPLEMENTED
    ),
)
def delete_me() -> None:
    """Delete the user's backend data and Firebase account."""
    raise ApiError(ErrorCode.NOT_IMPLEMENTED)
