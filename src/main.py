"""Create the FastAPI application and connect all shared services.

This is the best file to read first.  FastAPI imports ``app`` from here, runs
the startup hook once, serves requests through the included routers, and runs
the shutdown hook when the process stops.
"""

from fastapi import FastAPI
from routes import base, data, nlp
from motor.motor_asyncio import AsyncIOMotorClient
from helpers.config import get_settings
from stores.llm.LLMProviderFactory import LLMProviderFactory
from stores.vectordb.VectorDBProviderFactory import VectorDBProviderFactory
from stores.llm.templates.template_parser import TemplateParser

# ``app`` is the ASGI application object used by the Uvicorn command
# ``uvicorn main:app``.  Shared clients are attached to this object at startup
# so route handlers can reach them through ``request.app``.
app = FastAPI()

async def startup_span():
    """Create long-lived clients before the API accepts requests.

    The clients are intentionally created once instead of once per request.
    Opening a database or model client for every request would waste time and
    network connections.
    """
    settings = get_settings()

    # Motor is MongoDB's asynchronous Python client. Selecting a database with
    # square brackets does not query it yet; it creates a database handle.
    app.mongo_conn = AsyncIOMotorClient(settings.MONGODB_URL)
    app.db_client = app.mongo_conn[settings.MONGODB_DATABASE]

    # Factories keep provider selection in configuration. The rest of the app
    # can use the same methods whether OpenAI or Cohere is selected.
    llm_provider_factory = LLMProviderFactory(settings)
    vectordb_provider_factory = VectorDBProviderFactory(settings)

    # The generation client turns the final RAG prompt into a natural-language
    # answer. Setting a model here makes it ready for all later requests.
    app.generation_client = llm_provider_factory.create(provider=settings.GENERATION_BACKEND)
    app.generation_client.set_generation_model(model_id = settings.GENERATION_MODEL_ID)

    # The embedding client turns documents and questions into numeric vectors.
    # The configured size must match the vector database collection size.
    app.embedding_client = llm_provider_factory.create(provider=settings.EMBEDDING_BACKEND)
    app.embedding_client.set_embedding_model(model_id=settings.EMBEDDING_MODEL_ID,
                                             embedding_size=settings.EMBEDDING_MODEL_SIZE)
    
    # The vector database stores embeddings and finds the nearest document
    # chunks to a question.
    app.vectordb_client = vectordb_provider_factory.create(
        provider=settings.VECTOR_DB_BACKEND
    )
    app.vectordb_client.connect()

    # Prompt text is kept outside controller code so the app can switch between
    # the English and Arabic templates.
    app.template_parser = TemplateParser(
        language=settings.PRIMARY_LANG,
        default_language=settings.DEFAULT_LANG,
    )


async def shutdown_span():
    """Release clients that were created by :func:`startup_span`."""
    app.mongo_conn.close()
    app.vectordb_client.disconnect()

# Register lifecycle functions with this version of FastAPI. They are called
# by the framework; application code does not call them directly.
app.on_event("startup")(startup_span)
app.on_event("shutdown")(shutdown_span)

# Routers divide the HTTP API into welcome, data-processing, and NLP sections.
app.include_router(base.base_router)
app.include_router(data.data_router)
app.include_router(nlp.nlp_router)
