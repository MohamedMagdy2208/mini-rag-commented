"""Abstract contract implemented by each language-model provider."""

from abc import ABC, abstractmethod

class LLMInterface(ABC):
    """Let controllers use OpenAI and Cohere through the same method names.

    ``ABC`` prevents this incomplete base class from being instantiated. Each
    ``abstractmethod`` must be supplied by a concrete provider.
    """

    @abstractmethod
    def set_generation_model(self, model_id: str):
        """Select the model used by later text-generation calls."""
        pass

    @abstractmethod
    def set_embedding_model(self, model_id: str, embedding_size: int):
        """Select the embedding model and record its vector dimensions."""
        pass

    @abstractmethod
    def generate_text(self, prompt: str, chat_history: list=[], max_output_tokens: int=None,
                            temperature: float = None):
        """Return generated text, or ``None`` when provider setup fails."""
        pass

    @abstractmethod
    def embed_text(self, text: str, document_type: str = None):
        """Convert text into the numeric vector used for similarity search."""
        pass

    @abstractmethod
    def construct_prompt(self, prompt: str, role: str):
        """Build the provider-specific dictionary for one chat message."""
        pass
