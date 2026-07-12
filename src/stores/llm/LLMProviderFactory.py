
"""Create the configured OpenAI or Cohere provider."""

from .LLMEnums import LLMEnums
from .providers import OpenAIProvider, CoHereProvider

class LLMProviderFactory:
    """Centralize provider selection so controllers stay provider-agnostic."""

    def __init__(self, config: dict):
        """Store the Settings object containing credentials and defaults."""
        self.config = config

    def create(self, provider: str):
        """Return a configured provider instance, or ``None`` if unknown."""
        # Provider names are compared with Enum values to avoid spelling drift.
        if provider == LLMEnums.OPENAI.value:
            return OpenAIProvider(
                api_key = self.config.OPENAI_API_KEY,
                api_url = self.config.OPENAI_API_URL,
                default_input_max_characters=self.config.INPUT_DAFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.config.GENERATION_DAFAULT_MAX_TOKENS,
                default_generation_temperature=self.config.GENERATION_DAFAULT_TEMPERATURE
            )

        if provider == LLMEnums.COHERE.value:
            return CoHereProvider(
                api_key = self.config.COHERE_API_KEY,
                default_input_max_characters=self.config.INPUT_DAFAULT_MAX_CHARACTERS,
                default_generation_max_output_tokens=self.config.GENERATION_DAFAULT_MAX_TOKENS,
                default_generation_temperature=self.config.GENERATION_DAFAULT_TEMPERATURE
            )

        # Startup code expects a real provider, so an unsupported configuration
        # will fail when it tries to call a method on this ``None`` value.
        return None
