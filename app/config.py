from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings, read from environment variables or a local .env file."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # Contains the password, so keep it out of repr() and logs.
    database_url: str = Field(repr=False)


@lru_cache
def get_settings() -> Settings:
    return Settings()
