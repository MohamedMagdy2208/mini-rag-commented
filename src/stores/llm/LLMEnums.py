"""Provider names, chat roles, and embedding input categories."""

from enum import Enum

class LLMEnums(Enum):
    """Values accepted by ``GENERATION_BACKEND`` and ``EMBEDDING_BACKEND``."""

    OPENAI = "OPENAI"
    COHERE = "COHERE"

class OpenAIEnums(Enum):
    """Role strings required by OpenAI chat messages."""

    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"

class CoHereEnums(Enum):
    """Cohere chat roles and embedding input-type strings."""

    SYSTEM = "SYSTEM"
    USER = "USER"
    ASSISTANT = "CHATBOT"

    DOCUMENT = "search_document"
    QUERY = "search_query"


class DocumentTypeEnum(Enum):
    """Provider-independent document/query distinction used by controllers."""

    DOCUMENT = "document"
    QUERY = "query"
