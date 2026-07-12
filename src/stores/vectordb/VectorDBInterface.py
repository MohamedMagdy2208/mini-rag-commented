"""Abstract operations required from a vector database provider."""

from abc import ABC, abstractmethod
from typing import List
from models.db_schemes import RetrievedDocument

class VectorDBInterface(ABC):
    """Keep NLPController independent from Qdrant-specific SDK calls."""

    @abstractmethod
    def connect(self):
        """Prepare the provider for collection operations."""
        pass

    @abstractmethod
    def disconnect(self):
        """Release or drop the active provider client."""
        pass

    @abstractmethod
    def is_collection_existed(self, collection_name: str) -> bool:
        """Report whether a named vector collection is available."""
        pass

    @abstractmethod
    def list_all_collections(self) -> List:
        """Return provider information about all collections."""
        pass

    @abstractmethod
    def get_collection_info(self, collection_name: str) -> dict:
        """Return provider metadata for one collection."""
        pass

    @abstractmethod
    def delete_collection(self, collection_name: str):
        """Remove a collection and all vectors stored inside it."""
        pass

    @abstractmethod
    def create_collection(self, collection_name: str, 
                                embedding_size: int,
                                do_reset: bool = False):
        """Create vector storage, optionally deleting old data first."""
        pass

    @abstractmethod
    def insert_one(self, collection_name: str, text: str, vector: list,
                         metadata: dict = None, 
                         record_id: str = None):
        """Store one embedding with source text and optional metadata."""
        pass

    @abstractmethod
    def insert_many(self, collection_name: str, texts: list, 
                          vectors: list, metadata: list = None, 
                          record_ids: list = None, batch_size: int = 50):
        """Store parallel lists of records in bounded batches."""
        pass

    @abstractmethod
    def search_by_vector(self, collection_name: str, vector: list, limit: int) -> List[RetrievedDocument]:
        """Return the closest stored documents to a query vector."""
        pass
