"""Local Qdrant implementation of vector collection and search operations."""

from qdrant_client import models, QdrantClient
from ..VectorDBInterface import VectorDBInterface
from ..VectorDBEnums import DistanceMethodEnums
import logging
from typing import List
from models.db_schemes import RetrievedDocument

class QdrantDBProvider(VectorDBInterface):
    """Store embeddings locally and return their nearest neighbors."""

    def __init__(self, db_path: str, distance_method: str):
        """Translate application settings into Qdrant-specific values."""

        # The actual client is delayed until ``connect`` so construction and
        # resource startup remain separate steps.
        self.client = None
        self.db_path = db_path
        self.distance_method = None

        # Qdrant uses Enum members rather than the lowercase config strings.
        if distance_method == DistanceMethodEnums.COSINE.value:
            self.distance_method = models.Distance.COSINE
        elif distance_method == DistanceMethodEnums.DOT.value:
            self.distance_method = models.Distance.DOT

        self.logger = logging.getLogger(__name__)

    def connect(self):
        """Open an embedded Qdrant database at ``db_path``."""
        self.client = QdrantClient(path=self.db_path)

    def disconnect(self):
        """Drop this provider's reference to the Qdrant client."""
        self.client = None

    def is_collection_existed(self, collection_name: str) -> bool:
        """Ask Qdrant whether a collection name already exists."""
        return self.client.collection_exists(collection_name=collection_name)
    
    def list_all_collections(self) -> List:
        """Return Qdrant's collection-list response object."""
        return self.client.get_collections()
    
    def get_collection_info(self, collection_name: str) -> dict:
        """Return Qdrant metadata such as vector count and configuration."""
        return self.client.get_collection(collection_name=collection_name)
    
    def delete_collection(self, collection_name: str):
        """Delete an existing collection; do nothing when it is absent."""
        if self.is_collection_existed(collection_name):
            return self.client.delete_collection(collection_name=collection_name)
        
    def create_collection(self, collection_name: str, 
                                embedding_size: int,
                                do_reset: bool = False):
        """Ensure a correctly sized collection is available for insertion.

        Returns ``True`` only when a collection was created. An already-present
        collection returns ``False`` even though it remains usable.
        """
        if do_reset:
            # Reset discards every previously indexed vector for the project.
            _ = self.delete_collection(collection_name=collection_name)
        
        if not self.is_collection_existed(collection_name):
            # Vector size must exactly match the embedding model's output.
            _ = self.client.create_collection(
                collection_name=collection_name,
                vectors_config=models.VectorParams(
                    size=embedding_size,
                    distance=self.distance_method
                )
            )

            return True
        
        return False
    
    def insert_one(self, collection_name: str, text: str, vector: list,
                         metadata: dict = None, 
                         record_id: str = None):
        """Upload one vector and its text payload, returning success status."""
        
        # Qdrant cannot insert into a collection that has not been configured.
        if not self.is_collection_existed(collection_name):
            self.logger.error(f"Can not insert new record to non-existed collection: {collection_name}")
            return False
        
        try:
            # Payload data is returned alongside search scores later, allowing
            # RAG to use the original text without another MongoDB lookup.
            _ = self.client.upload_records(
                collection_name=collection_name,
                records=[
                    models.Record(
                        id=[record_id],
                        vector=vector,
                        payload={
                            "text": text, "metadata": metadata
                        }
                    )
                ]
            )
        except Exception as e:
            self.logger.error(f"Error while inserting batch: {e}")
            return False

        return True
    
    def insert_many(self, collection_name: str, texts: list, 
                          vectors: list, metadata: list = None, 
                          record_ids: list = None, batch_size: int = 50):
        """Upload parallel text/vector lists in batches.

        Missing metadata becomes ``None`` for every item. Missing record IDs
        become consecutive integers starting at zero.
        """
        
        # Normalize optional inputs so all parallel lists can be sliced alike.
        if metadata is None:
            metadata = [None] * len(texts)

        if record_ids is None:
            record_ids = list(range(0, len(texts)))

        # Each loop creates at most ``batch_size`` Qdrant Record objects.
        for i in range(0, len(texts), batch_size):
            batch_end = i + batch_size

            batch_texts = texts[i:batch_end]
            batch_vectors = vectors[i:batch_end]
            batch_metadata = metadata[i:batch_end]
            batch_record_ids = record_ids[i:batch_end]

            # Position x must refer to the same logical item in all four lists.
            batch_records = [
                models.Record(
                    id=batch_record_ids[x],
                    vector=batch_vectors[x],
                    payload={
                        "text": batch_texts[x], "metadata": batch_metadata[x]
                    }
                )

                for x in range(len(batch_texts))
            ]

            try:
                _ = self.client.upload_records(
                    collection_name=collection_name,
                    records=batch_records,
                )
            except Exception as e:
                self.logger.error(f"Error while inserting batch: {e}")
                return False

        return True
        
    def search_by_vector(self, collection_name: str, vector: list, limit: int = 5):
        """Return up to ``limit`` nearest texts as RetrievedDocument models."""

        # Qdrant applies the distance method configured when the collection was
        # created and returns results from best match to weaker match.
        results = self.client.search(
            collection_name=collection_name,
            query_vector=vector,
            limit=limit
        )

        if not results or len(results) == 0:
            return None
        
        # Convert provider objects into a stable Pydantic response used by the
        # API layer. Only text and score are exposed here.
        return [
            RetrievedDocument(**{
                "score": result.score,
                "text": result.payload["text"],
            })
            for result in results
        ]

