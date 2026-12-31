from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Header, Security, status

from app.auth.security import firebase_token
from app.errors import ApiError, ErrorCode, error_responses
from app.stories.schemas import GenerateStoryRequest, Generation, GenerationAccepted

router = APIRouter(prefix="/stories", tags=["stories"], dependencies=[Security(firebase_token)])


@router.post(
    "/generate",
    status_code=status.HTTP_202_ACCEPTED,
    responses=error_responses(
        ErrorCode.INVALID_INPUT,
        ErrorCode.INVALID_TOKEN,
        ErrorCode.NO_CREDITS,
        ErrorCode.GUEST_NOT_ALLOWED,
        ErrorCode.UNSAFE_TOPIC,
        ErrorCode.RATE_LIMITED,
        ErrorCode.NOT_IMPLEMENTED,
    ),
)
def generate_story(
    request: GenerateStoryRequest,
    idempotency_key: Annotated[
        str,
        Header(
            min_length=1,
            max_length=255,
            description="Unique per story. A retry with the same key returns the same "
            "generation and never charges again.",
        ),
    ],
) -> GenerationAccepted:
    """Start generating a story and quiz. Costs one credit."""
    raise ApiError(ErrorCode.NOT_IMPLEMENTED)


@router.get(
    "/generations/{generation_id}",
    responses=error_responses(
        ErrorCode.INVALID_INPUT,
        ErrorCode.INVALID_TOKEN,
        ErrorCode.NOT_FOUND,
        ErrorCode.RATE_LIMITED,
        ErrorCode.NOT_IMPLEMENTED,
    ),
)
def get_generation(generation_id: UUID) -> Generation:
    """Return the progress of a generation, with the story and quiz once it is done."""
    raise ApiError(ErrorCode.NOT_IMPLEMENTED)
