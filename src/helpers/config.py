"""Load typed application settings from environment variables and ``.env``."""

from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    """Configuration contract shared by routes, controllers, and providers.

    Pydantic converts environment strings to the annotated Python types and
    raises a validation error at startup when a required value is missing.
    """

    # Values displayed by the welcome endpoint.
    APP_NAME: str
    APP_VERSION: str
    OPENAI_API_KEY: str

    # Upload rules. ``FILE_MAX_SIZE`` is interpreted as megabytes by
    # DataController; ``FILE_DEFAULT_CHUNK_SIZE`` is bytes read per disk write.
    FILE_ALLOWED_TYPES: list
    FILE_MAX_SIZE: int
    FILE_DEFAULT_CHUNK_SIZE: int

    # MongoDB connection used for project, asset, and text-chunk metadata.
    MONGODB_URL: str
    MONGODB_DATABASE: str

    # Provider names select implementations in LLMProviderFactory.
    GENERATION_BACKEND: str
    EMBEDDING_BACKEND: str

    # Provider credentials and an optional OpenAI-compatible base URL.
    OPENAI_API_KEY: str = None
    OPENAI_API_URL: str = None
    COHERE_API_KEY: str = None

    # Model IDs and defaults used by the provider classes. ``DAFAULT`` is a
    # spelling used by the existing environment contract, so it is preserved.
    GENERATION_MODEL_ID: str = None
    EMBEDDING_MODEL_ID: str = None
    EMBEDDING_MODEL_SIZE: int = None
    INPUT_DAFAULT_MAX_CHARACTERS: int = None
    GENERATION_DAFAULT_MAX_TOKENS: int = None
    GENERATION_DAFAULT_TEMPERATURE: float = None

    # Qdrant local storage and similarity settings.
    VECTOR_DB_BACKEND : str
    VECTOR_DB_PATH : str
    VECTOR_DB_DISTANCE_METHOD: str = None

    # Prompt language with a fallback when a locale file is unavailable.
    PRIMARY_LANG: str = "en"
    DEFAULT_LANG: str = "en"

    class Config:
        """Tell Pydantic Settings where local development values are stored."""

        # Read values from src/.env when the server is started from src/.
        env_file = ".env"

def get_settings():
    """Return a newly validated settings object for dependency injection."""
    return Settings()
