"""File extensions supported by the processing controller."""

from enum import Enum

class ProcessingEnum(Enum):
    """Map each supported extension to its loader selection value."""

    TXT = ".txt"
    PDF = ".pdf"
