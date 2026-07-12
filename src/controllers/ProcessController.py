"""Load uploaded TXT/PDF files and split their text into smaller documents."""

from .BaseController import BaseController
from .ProjectController import ProjectController
import os
from langchain_community.document_loaders import TextLoader
from langchain_community.document_loaders import PyMuPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from models import ProcessingEnum

class ProcessController(BaseController):
    """Perform the file-to-text-chunks stage of the RAG ingestion pipeline."""

    def __init__(self, project_id: str):
        """Bind processing to one project's upload directory."""
        super().__init__()

        self.project_id = project_id
        self.project_path = ProjectController().get_project_path(project_id=project_id)

    def get_file_extension(self, file_id: str):
        """Return the final extension, including its leading period."""
        return os.path.splitext(file_id)[-1]

    def get_file_loader(self, file_id: str):
        """Select a LangChain loader or return ``None`` for unusable files.

        A file is unusable when it is missing or its extension is not one of
        the values supported by :class:`ProcessingEnum`.
        """
        file_ext = self.get_file_extension(file_id=file_id)
        file_path = os.path.join(
            self.project_path,
            file_id
        )

        # Do not ask a loader to open a path that is not on disk.
        if not os.path.exists(file_path):
            return None

        # TextLoader returns one or more Document objects containing text and
        # metadata; UTF-8 is explicit so results do not depend on the OS locale.
        if file_ext == ProcessingEnum.TXT.value:
            return TextLoader(file_path, encoding="utf-8")

        # PyMuPDFLoader extracts PDF text, generally producing one Document per
        # page and retaining page information in each document's metadata.
        if file_ext == ProcessingEnum.PDF.value:
            return PyMuPDFLoader(file_path)
        
        return None

    def get_file_content(self, file_id: str):
        """Run the selected loader and return its documents, or ``None``."""
        loader = self.get_file_loader(file_id=file_id)
        if loader:
            return loader.load()

        return None

    def process_file_content(self, file_content: list, file_id: str,
                            chunk_size: int=100, overlap_size: int=20):
        """Split loaded documents while preserving their source metadata.

        ``chunk_size`` and ``overlap_size`` are character counts because
        ``len`` is supplied as the splitter's length function. Overlap repeats
        a small section between neighboring chunks to retain context.
        """
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=overlap_size,
            length_function=len,
        )

        # The splitter expects text and metadata as parallel lists. Entry N in
        # the metadata list belongs to entry N in the text list.
        file_content_texts = [
            rec.page_content
            for rec in file_content
        ]

        file_content_metadata = [
            rec.metadata
            for rec in file_content
        ]

        # ``create_documents`` returns new LangChain Document objects whose
        # page_content values are small enough for later embedding calls.
        chunks = text_splitter.create_documents(
            file_content_texts,
            metadatas=file_content_metadata
        )

        return chunks


    

