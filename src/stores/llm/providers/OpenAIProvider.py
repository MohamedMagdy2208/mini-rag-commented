"""OpenAI implementation of generation, embeddings, and chat messages."""

from ..LLMInterface import LLMInterface
from ..LLMEnums import OpenAIEnums
from openai import OpenAI
import logging

class OpenAIProvider(LLMInterface):
    """Adapt the OpenAI SDK to the application's small LLM interface."""

    def __init__(self, api_key: str, api_url: str=None,
                       default_input_max_characters: int=1000,
                       default_generation_max_output_tokens: int=1000,
                       default_generation_temperature: float=0.1):
        """Create the SDK client but leave model IDs to startup configuration.

        ``api_url`` supports an OpenAI-compatible server such as a local model
        gateway. When it is empty, the SDK uses OpenAI's normal base URL.
        """
        
        self.api_key = api_key
        self.api_url = api_url

        self.default_input_max_characters = default_input_max_characters
        self.default_generation_max_output_tokens = default_generation_max_output_tokens
        self.default_generation_temperature = default_generation_temperature

        # Generation and embedding may use different models, so both are kept.
        self.generation_model_id = None

        self.embedding_model_id = None
        self.embedding_size = None

        # The SDK client performs synchronous network calls in this snapshot.
        self.client = OpenAI(
            api_key = self.api_key,
            base_url = self.api_url if self.api_url and len(self.api_url) else None
        )

        # Controllers read ``enums.SYSTEM`` without knowing which provider is
        # active; this attribute exposes the correct role vocabulary.
        self.enums = OpenAIEnums
        self.logger = logging.getLogger(__name__)

    def set_generation_model(self, model_id: str):
        """Remember the model name used by ``generate_text``."""
        self.generation_model_id = model_id

    def set_embedding_model(self, model_id: str, embedding_size: int):
        """Remember the embedding model and expected vector length."""
        self.embedding_model_id = model_id
        self.embedding_size = embedding_size

    def process_text(self, text: str):
        """Trim surrounding space and cap prompt text by character count."""
        return text[:self.default_input_max_characters].strip()

    def generate_text(self, prompt: str, chat_history: list=[], max_output_tokens: int=None,
                            temperature: float = None):
        """Append the user prompt, call chat completions, and return its text.

        The supplied ``chat_history`` list is modified in place. The existing
        mutable default means calls that omit the list can share state; routes
        in this project pass a fresh list explicitly.
        """
        
        if not self.client:
            self.logger.error("OpenAI client was not set")
            return None

        # Model IDs are set separately in main.py. Guarding here turns missing
        # setup into a logged ``None`` rather than an invalid SDK request.
        if not self.generation_model_id:
            self.logger.error("Generation model for OpenAI was not set")
            return None
        
        # Falsy values select defaults; notably, temperature=0.0 is treated as
        # missing by this expression in the current implementation.
        max_output_tokens = max_output_tokens if max_output_tokens else self.default_generation_max_output_tokens
        temperature = temperature if temperature else self.default_generation_temperature

        # Add the current request after any system/history messages supplied by
        # NLPController.
        chat_history.append(
            self.construct_prompt(prompt=prompt, role=OpenAIEnums.USER.value)
        )

        # This is the actual external generation request.
        response = self.client.chat.completions.create(
            model = self.generation_model_id,
            messages = chat_history,
            max_tokens = max_output_tokens,
            temperature = temperature
        )

        if not response or not response.choices or len(response.choices) == 0 or not response.choices[0].message:
            self.logger.error("Error while generating text with OpenAI")
            return None

        return response.choices[0].message.content


    def embed_text(self, text: str, document_type: str = None):
        """Return the first embedding vector produced for ``text``.

        OpenAI does not use this project's document/query distinction, so the
        ``document_type`` parameter is accepted for interface compatibility.
        """
        
        if not self.client:
            self.logger.error("OpenAI client was not set")
            return None

        if not self.embedding_model_id:
            self.logger.error("Embedding model for OpenAI was not set")
            return None
        
        # The embeddings endpoint returns a list because it can accept batches;
        # this method sends one text and returns item zero.
        response = self.client.embeddings.create(
            model = self.embedding_model_id,
            input = text,
        )

        if not response or not response.data or len(response.data) == 0 or not response.data[0].embedding:
            self.logger.error("Error while embedding text with OpenAI")
            return None

        return response.data[0].embedding

    def construct_prompt(self, prompt: str, role: str):
        """Build OpenAI's ``role``/``content`` message representation."""
        return {
            "role": role,
            "content": self.process_text(prompt)
        }
    


    

