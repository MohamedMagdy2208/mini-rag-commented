"""Pydantic shapes for stored text chunks and vector-search results."""

from pydantic import BaseModel, Field, validator
from typing import Optional
from bson.objectid import ObjectId

class DataChunk(BaseModel):
    """Represent a small piece of an uploaded document and its relationships."""

    id: Optional[ObjectId] = Field(None, alias="_id")
    chunk_text: str = Field(..., min_length=1)
    chunk_metadata: dict
    chunk_order: int = Field(..., gt=0)
    # These IDs link the chunk to its project and original uploaded asset.
    chunk_project_id: ObjectId
    chunk_asset_id: ObjectId

    class Config:
        """Allow BSON ObjectId fields during Pydantic validation."""
        arbitrary_types_allowed = True

    @classmethod
    def get_indexes(cls):
        """Declare the index used to page through a project's chunks."""
        return [
            {
                "key": [
                    ("chunk_project_id", 1)
                ],
                "name": "chunk_project_id_index_1",
                "unique": False
            }
        ]
    
class RetrievedDocument(BaseModel):
    """JSON-friendly text and similarity score returned from Qdrant."""

    text: str
    score: float
