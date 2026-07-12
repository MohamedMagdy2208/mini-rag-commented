"""Validate uploaded files and choose safe, collision-resistant disk paths."""

from .BaseController import BaseController
from .ProjectController import ProjectController
from fastapi import UploadFile
from models import ResponseSignal
import re
import os

class DataController(BaseController):
    """Apply upload rules before a route writes a file to disk."""
    
    def __init__(self):
        """Prepare the byte conversion used by the megabyte size setting."""
        super().__init__()
        self.size_scale = 1048576  # 1 MiB in bytes

    def validate_uploaded_file(self, file: UploadFile):
        """Return ``(is_valid, response_signal)`` without writing the file.

        The MIME type and size come from FastAPI's upload metadata. This method
        does not inspect the file contents themselves.
        """
        # Reject file types that are not listed in FILE_ALLOWED_TYPES.
        if file.content_type not in self.app_settings.FILE_ALLOWED_TYPES:
            return False, ResponseSignal.FILE_TYPE_NOT_SUPPORTED.value

        # Convert the configured megabyte limit to bytes before comparison.
        if file.size > self.app_settings.FILE_MAX_SIZE * self.size_scale:
            return False, ResponseSignal.FILE_SIZE_EXCEEDED.value

        return True, ResponseSignal.FILE_VALIDATED_SUCCESS.value

    def generate_unique_filepath(self, orig_file_name: str, project_id: str):
        """Build a project-scoped path and return it with its stored file ID.

        ``ProjectController`` creates the project directory as a side effect.
        The random prefix prevents two uploads with the same original name from
        overwriting one another.
        """
        random_key = self.generate_random_string()
        project_path = ProjectController().get_project_path(project_id=project_id)

        cleaned_file_name = self.get_clean_file_name(
            orig_file_name=orig_file_name
        )

        new_file_path = os.path.join(
            project_path,
            random_key + "_" + cleaned_file_name
        )

        # A collision is unlikely, but keep generating until the path is free.
        while os.path.exists(new_file_path):
            random_key = self.generate_random_string()
            new_file_path = os.path.join(
                project_path,
                random_key + "_" + cleaned_file_name
            )

        return new_file_path, random_key + "_" + cleaned_file_name

    def get_clean_file_name(self, orig_file_name: str):
        """Remove path separators and most punctuation from an upload name."""

        # Keep only Unicode word characters, underscores, and periods. This
        # also removes spaces and prevents ``../`` path traversal sequences.
        cleaned_file_name = re.sub(r'[^\w.]', '', orig_file_name.strip())

        # This is defensive: the regular expression above normally removes all
        # spaces before this line is reached.
        cleaned_file_name = cleaned_file_name.replace(" ", "_")

        return cleaned_file_name


