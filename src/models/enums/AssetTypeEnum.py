"""Types of source assets that may belong to a project."""

from enum import Enum

class AssetTypeEnum(Enum):
    """Identify file-backed assets in MongoDB queries."""

    FILE = "file"
