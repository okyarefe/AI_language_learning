from openai import OpenAI

from app.config import Settings
from app.generation.generator import StoryGenerator
from app.generation.openai_generator import OpenAIStoryGenerator

TIMEOUT_SECONDS = 120


def create_story_generator(settings: Settings) -> StoryGenerator:
    """Create the AI provider chosen in the settings. A new provider is added here."""
    match settings.story_provider:
        case "openai":
            if settings.openai_api_key is None:
                raise ValueError("OPENAI_API_KEY is missing. Add it to .env")
            client = OpenAI(
                api_key=settings.openai_api_key.get_secret_value(),
                timeout=TIMEOUT_SECONDS,
                max_retries=1,
            )
            return OpenAIStoryGenerator(client, settings.story_model, settings.story_max_cost_usd)
