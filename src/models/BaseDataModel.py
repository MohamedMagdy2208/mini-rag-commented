"""Base state shared by MongoDB model/service classes."""

from helpers.config import get_settings, Settings

class BaseDataModel:
    """Keep a database handle and validated settings on each model service."""

    def __init__(self, db_client: object):
        """Store the Motor database handle supplied by FastAPI startup."""
        self.db_client = db_client
        self.app_settings = get_settings()
