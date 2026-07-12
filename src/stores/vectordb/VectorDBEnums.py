"""Supported vector database and similarity-distance configuration values."""

from enum import Enum

class VectorDBEnums(Enum):
    """Values accepted by the ``VECTOR_DB_BACKEND`` setting."""

    QDRANT = "QDRANT"

class DistanceMethodEnums(Enum):
    """Ways Qdrant can compare two embedding vectors."""

    # Cosine focuses on vector direction; dot product also reflects magnitude.
    COSINE = "cosine"
    DOT = "dot"
