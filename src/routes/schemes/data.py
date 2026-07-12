"""Pydantic request-body models used by data-processing endpoints."""

from pydantic import BaseModel
from typing import Optional

class ProcessRequest(BaseModel):
    """Options for converting uploaded files into persistent text chunks.

    ``file_id=None`` processes all project files. Chunk and overlap sizes are
    character counts. ``do_reset=1`` deletes old project chunks first.
    """

    file_id: str = None
    chunk_size: Optional[int] = 100
    overlap_size: Optional[int] = 20
    do_reset: Optional[int] = 0
