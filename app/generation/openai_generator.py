import logging
import time
from typing import override

from openai import OpenAI

from app.generation.generator import MAX_ATTEMPTS, AiAnswer, StoryGenerator
from app.generation.prompt import build_input, build_instructions
from app.generation.schemas import StoryOutput, StoryRequest

logger = logging.getLogger(__name__)

# US dollars for 1 million tokens: (input, output). Add a model here before using it.
# https://developers.openai.com/api/docs/pricing
PRICES = {
    "gpt-6-luna": (0.10, 0.50),
    "gpt-5.6-luna": (0.20, 1.20),
    "gpt-5.4-mini": (0.75, 4.50),
}
MILLION = 1_000_000

# More than our prompt needs. Only used to work out how much the AI may write.
MAX_INPUT_TOKENS = 2_000


class OpenAIStoryGenerator(StoryGenerator):
    """Asks OpenAI to write a story. The only file that knows about OpenAI."""

    def __init__(self, client: OpenAI, model: str, max_cost_usd: float) -> None:
        if model not in PRICES:
            raise ValueError(f"Add the price of {model} to PRICES in openai_generator.py")
        self.client = client
        self.model = model
        self.input_price, self.output_price = PRICES[model]

        money_per_attempt = max_cost_usd / MAX_ATTEMPTS
        money_for_output = money_per_attempt - self.cost(MAX_INPUT_TOKENS, 0)
        self.max_output_tokens = int(money_for_output * MILLION / self.output_price)

    @override
    def generate(self, request: StoryRequest) -> AiAnswer:
        started = time.monotonic()
        response = self.client.responses.create(
            model=self.model,
            instructions=build_instructions(request),
            input=build_input(request),
            text={
                "format": {
                    "type": "json_schema",
                    "name": "story",
                    "schema": StoryOutput.model_json_schema(),
                    "strict": True,
                }
            },
            reasoning={"effort": "low"},
            max_output_tokens=self.max_output_tokens,
            store=False,
        )

        input_tokens = response.usage.input_tokens if response.usage else 0
        output_tokens = response.usage.output_tokens if response.usage else 0
        cost = self.cost(input_tokens, output_tokens)
        logger.info(
            "OpenAI answered: model=%s status=%s seconds=%.1f input_tokens=%d output_tokens=%d "
            "cost_usd=%.5f",
            self.model,
            response.status,
            time.monotonic() - started,
            input_tokens,
            output_tokens,
            cost,
        )
        return AiAnswer(text=response.output_text, cost_usd=cost)

    def cost(self, input_tokens: int, output_tokens: int) -> float:
        """Close to the real price. Ignores the small price differences of OpenAI's cache."""
        return (input_tokens * self.input_price + output_tokens * self.output_price) / MILLION
