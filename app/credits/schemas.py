from pydantic import Field

from app.schemas import ApiResponse


class Usage(ApiResponse):
    credits_left: int = Field(ge=0, description="Always 0 for guests.")
    is_premium: bool
