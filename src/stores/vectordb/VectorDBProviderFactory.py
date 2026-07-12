"""Create the vector database selected by application settings."""

from .providers import QdrantDBProvider
from .VectorDBEnums import VectorDBEnums
from controllers.BaseController import BaseController

class VectorDBProviderFactory:
    """Hide provider construction and local storage-path setup from main.py."""

    def __init__(self, config):
        """Store Settings and reuse BaseController's path helper."""
        self.config = config
        self.base_controller = BaseController()

    def create(self, provider: str):
        """Return a Qdrant provider, or ``None`` for an unknown backend."""
        if provider == VectorDBEnums.QDRANT.value:
            # This snapshot uses Qdrant's embedded local mode. Vector data is
            # written beneath src/assets/database rather than sent to a server.
            db_path = self.base_controller.get_database_path(db_name=self.config.VECTOR_DB_PATH)

            return QdrantDBProvider(
                db_path=db_path,
                distance_method=self.config.VECTOR_DB_DISTANCE_METHOD,
            )
        
        return None
