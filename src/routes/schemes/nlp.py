"""Pydantic request-body models used by vector and RAG endpoints."""

from pydantic import BaseModel
from typing import Optional

class PushRequest(BaseModel):
    """Control whether vector indexing recreates the project collection."""

    do_reset: Optional[int] = 0

class SearchRequest(BaseModel):
    """Carry a natural-language query and maximum result count."""

    text: str
    limit: Optional[int] = 5
