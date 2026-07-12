"""MongoDB collection names shared by persistence model classes."""

from enum import Enum

class DataBaseEnum(Enum):
    """Avoid scattering collection-name string literals through the code."""

    COLLECTION_PROJECT_NAME = "projects"
    COLLECTION_CHUNK_NAME = "chunks"
    COLLECTION_ASSET_NAME = "assets"

