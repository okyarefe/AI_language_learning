from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Contains the password, so keep it out of repr() and logs.
    database_url: str = Field(repr=False)

    # Which AI writes the stories. To add a provider, add its name here.
    story_provider: Literal["openai"] = "openai"
    story_model: str = "gpt-6-luna"
    # The most one story may cost, including a second attempt.
    story_max_cost_usd: float = 0.01
    # Optional, so the API also starts without it. Only story generation needs it.
    openai_api_key: SecretStr | None = None

    # Routes without login, for development only. Never turn this on in production.
    dev_routes: bool = False


@lru_cache
def get_settings() -> Settings:
    return Settings()
