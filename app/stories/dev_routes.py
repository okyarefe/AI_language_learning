"""A route for trying story generation during development.

It has no login and no credits, so it is off unless DEV_ROUTES=true. Issue #8 adds the real route.
"""

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends

from app.config import get_settings
from app.errors import ApiError, ErrorCode, error_responses
from app.generation.factory import create_story_generator
from app.generation.generator import InvalidStoryError, StoryGenerator, generate_story
from app.generation.schemas import StoryRequest
from app.stories.schemas import StoryResponse, to_response

router = APIRouter(prefix="/dev", tags=["development"])


@lru_cache
def get_story_generator() -> StoryGenerator:
    """Create the generator once and reuse it for every request."""
    return create_story_generator(get_settings())


StoryGeneratorDep = Annotated[StoryGenerator, Depends(get_story_generator)]


@router.post("/stories/generate", responses=error_responses(ErrorCode.INVALID_INPUT))
def generate(request: StoryRequest, generator: StoryGeneratorDep) -> StoryResponse:
    """Generate a story and wait for it. Calls the real AI, so it costs a little money."""
    try:
        result = generate_story(generator, request)
    except InvalidStoryError as error:
        raise ApiError(ErrorCode.INTERNAL_ERROR, "The story could not be written.") from error
    return to_response(result)
