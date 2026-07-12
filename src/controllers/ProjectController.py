"""Map project IDs to their upload directories on disk."""

from .BaseController import BaseController
from fastapi import UploadFile
from models import ResponseSignal
import os

class ProjectController(BaseController):
    """Own the filesystem location used for each project's source files."""
    
    def __init__(self):
        """Initialize the shared paths from :class:`BaseController`."""
        super().__init__()

    def get_project_path(self, project_id: str):
        """Return ``assets/files/<project_id>`` and create it when absent."""
        project_dir = os.path.join(
            self.files_dir,
            project_id
        )

        # Upload and processing routes both call this method, so a missing
        # project directory is created automatically on first use.
        if not os.path.exists(project_dir):
            os.makedirs(project_dir)

        return project_dir

    
