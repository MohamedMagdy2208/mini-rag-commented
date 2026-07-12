"""Shared filesystem and configuration helpers for controller classes."""

from helpers.config import get_settings, Settings
import os
import random
import string

class BaseController:
    """Provide paths and small helpers used by the specialized controllers."""
    
    def __init__(self):
        """Load settings and calculate paths relative to the ``src`` folder."""
        self.app_settings = get_settings()
        
        # ``__file__`` points to src/controllers/BaseController.py. Moving up
        # twice gives src/, making the paths independent of the current shell.
        self.base_dir = os.path.dirname( os.path.dirname(__file__) )
        self.files_dir = os.path.join(
            self.base_dir,
            "assets/files"
        )

        self.database_dir = os.path.join(
            self.base_dir,
            "assets/database"
        )
        
    def generate_random_string(self, length: int=12):
        """Create a lowercase identifier used to avoid filename collisions."""
        return ''.join(random.choices(string.ascii_lowercase + string.digits, k=length))

    def get_database_path(self, db_name: str):
        """Return a local vector-database path, creating it when absent.

        Calling this method changes the filesystem because ``os.makedirs`` is
        used when the requested directory does not exist.
        """
        database_path = os.path.join(
            self.database_dir, db_name
        )

        # Qdrant local mode expects its storage directory to exist.
        if not os.path.exists(database_path):
            os.makedirs(database_path)

        return database_path
