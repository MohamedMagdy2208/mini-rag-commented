"""Pydantic shape and MongoDB index declarations for uploaded assets."""

from pydantic import BaseModel, Field, validator
from typing import Optional
from bson.objectid import ObjectId
from datetime import datetime

class Asset(BaseModel):
    """Describe a source file while its actual bytes remain on disk."""

    id: Optional[ObjectId] = Field(None, alias="_id")
    # This ObjectId links the asset back to the projects collection.
    asset_project_id: ObjectId
    asset_type: str = Field(..., min_length=1)
    asset_name: str = Field(..., min_length=1)
    asset_size: int = Field(ge=0, default=None)
    # Optional provider-specific details can be stored without changing schema.
    asset_config: dict = Field(default=None)
    # This tutorial snapshot supplies the current-time callable as the default.
    asset_pushed_at: datetime = Field(default=datetime.utcnow)

    class Config:
        """Allow BSON ObjectId fields during Pydantic validation."""
        arbitrary_types_allowed = True

    @classmethod
    def get_indexes(cls):
        """Declare indexes for project lookup and filename uniqueness."""
        return [
            {
                # The same generated filename cannot occur twice in one project.
                "key": [
                    ("asset_project_id", 1)
                ],
                "name": "asset_project_id_index_1",
                "unique": False
            },
            {
                "key": [
                    ("asset_project_id", 1),
                    ("asset_name", 1)
                ],
                "name": "asset_project_id_name_index_1",
                "unique": True
            },
        ]
