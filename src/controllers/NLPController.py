"""Coordinate embeddings, vector retrieval, prompt construction, and answers."""

from .BaseController import BaseController
from models.db_schemes import Project, DataChunk
from stores.llm.LLMEnums import DocumentTypeEnum
from typing import List
import json

class NLPController(BaseController):
    """Implement the retrieval-augmented generation (RAG) workflow."""

    def __init__(self, vectordb_client, generation_client, 
                 embedding_client, template_parser):
        """Receive already-configured providers from the FastAPI application."""
        super().__init__()

        self.vectordb_client = vectordb_client
        self.generation_client = generation_client
        self.embedding_client = embedding_client
        self.template_parser = template_parser

    def create_collection_name(self, project_id: str):
        """Keep each project's vectors in a separate Qdrant collection."""
        return f"collection_{project_id}".strip()
    
    def reset_vector_db_collection(self, project: Project):
        """Delete all indexed vectors for a project and return Qdrant's result."""
        collection_name = self.create_collection_name(project_id=project.project_id)
        return self.vectordb_client.delete_collection(collection_name=collection_name)
    
    def get_vector_db_collection_info(self, project: Project):
        """Convert Qdrant's collection object into JSON-compatible data."""
        collection_name = self.create_collection_name(project_id=project.project_id)
        collection_info = self.vectordb_client.get_collection_info(collection_name=collection_name)

        # Qdrant returns model objects. The dump/load round trip recursively
        # replaces those objects with their attribute dictionaries.
        return json.loads(
            json.dumps(collection_info, default=lambda x: x.__dict__)
        )
    
    def index_into_vector_db(self, project: Project, chunks: List[DataChunk],
                                   chunks_ids: List[int], 
                                   do_reset: bool = False):
        """Embed stored chunks and insert them into the project's collection.

        When ``do_reset`` is true, the old collection is deleted before it is
        recreated. The chunk IDs are reused as vector record IDs so MongoDB and
        Qdrant records can be related.
        """
        
        # Step 1: derive the project-specific collection name.
        collection_name = self.create_collection_name(project_id=project.project_id)

        # Step 2: prepare parallel text, metadata, and vector lists. Document
        # mode lets providers such as Cohere optimize embeddings for retrieval.
        texts = [ c.chunk_text for c in chunks ]
        metadata = [ c.chunk_metadata for c in  chunks]
        vectors = [
            self.embedding_client.embed_text(text=text, 
                                             document_type=DocumentTypeEnum.DOCUMENT.value)
            for text in texts
        ]

        # Step 3: create the collection if needed. Its vector size must equal
        # the number of values produced by the embedding model.
        _ = self.vectordb_client.create_collection(
            collection_name=collection_name,
            embedding_size=self.embedding_client.embedding_size,
            do_reset=do_reset,
        )

        # Step 4: upload all records in provider-managed batches.
        _ = self.vectordb_client.insert_many(
            collection_name=collection_name,
            texts=texts,
            metadata=metadata,
            vectors=vectors,
            record_ids=chunks_ids,
        )

        return True

    def search_vector_db_collection(self, project: Project, text: str, limit: int = 10):
        """Return the nearest document chunks, or ``False`` when none exist."""

        # Step 1: questions search the same collection used during indexing.
        collection_name = self.create_collection_name(project_id=project.project_id)

        # Step 2: embed the question in query mode. Search compares this vector
        # with the document vectors created by ``index_into_vector_db``.
        vector = self.embedding_client.embed_text(text=text, 
                                                 document_type=DocumentTypeEnum.QUERY.value)

        if not vector or len(vector) == 0:
            return False

        # Step 3: Qdrant ranks records by the configured similarity method.
        results = self.vectordb_client.search_by_vector(
            collection_name=collection_name,
            vector=vector,
            limit=limit
        )

        if not results:
            return False

        return results
    
    def answer_rag_question(self, project: Project, query: str, limit: int = 10):
        """Retrieve context and ask the generation model to answer the query.

        The three-value return lets the route expose both the answer and the
        exact prompt/chat history used to generate it. Empty retrieval returns
        ``(None, None, None)`` instead of calling the model without context.
        """
        
        answer, full_prompt, chat_history = None, None, None

        # Step 1: retrieve chunks related by meaning, not exact keyword match.
        retrieved_documents = self.search_vector_db_collection(
            project=project,
            text=query,
            limit=limit,
        )

        if not retrieved_documents or len(retrieved_documents) == 0:
            return answer, full_prompt, chat_history
        
        # Step 2: render one prompt section per retrieved document, followed by
        # the user's question. TemplateParser selects English or Arabic text.
        system_prompt = self.template_parser.get("rag", "system_prompt")

        documents_prompts = "\n".join([
            self.template_parser.get("rag", "document_prompt", {
                    "doc_num": idx + 1,
                    "chunk_text": doc.text,
            })
            for idx, doc in enumerate(retrieved_documents)
        ])

        footer_prompt = self.template_parser.get("rag", "footer_prompt", {
            "query": query
        })

        # Step 3: provider-specific prompt construction handles differences
        # such as OpenAI's ``content`` key and Cohere's ``text`` key.
        chat_history = [
            self.generation_client.construct_prompt(
                prompt=system_prompt,
                role=self.generation_client.enums.SYSTEM.value,
            )
        ]

        full_prompt = "\n\n".join([ documents_prompts,  footer_prompt])

        # Step 4: send the retrieved context and question to the LLM.
        answer = self.generation_client.generate_text(
            prompt=full_prompt,
            chat_history=chat_history
        )

        return answer, full_prompt, chat_history

