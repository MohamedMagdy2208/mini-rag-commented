"""Pydantic shape and MongoDB index declarations for projects."""

from pydantic import BaseModel, Field, validator
from typing import Optional
from bson.objectid import ObjectId

class Project(BaseModel):
    """Represent one logical document collection owned by an external ID."""

    # MongoDB names its primary key ``_id``. The alias lets Python code use the
    # clearer attribute name ``id`` while serialization still uses ``_id``.
    id: Optional[ObjectId] = Field(None, alias="_id")
    project_id: str = Field(..., min_length=1)

    @validator('project_id')
    def validate_project_id(cls, value):
        """Reject empty IDs and characters unsafe for the project directory."""
        if not value.isalnum():
            raise ValueError('project_id must be alphanumeric')
        
        return value

    class Config:
        """Permit BSON ObjectId values in the validated model."""

        # ObjectId is a BSON type rather than a built-in Pydantic scalar.
        arbitrary_types_allowed = True

    @classmethod
    def get_indexes(cls):
        """Declare the unique MongoDB index used by ``ProjectModel``."""
        return [
            {
                "key": [
                    ("project_id", 1)
                ],
                "name": "project_id_index_1",
                # One external project_id must map to only one document.
                "unique": True
            }
        ]
