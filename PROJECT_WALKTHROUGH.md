# Mini-RAG project walkthrough

This guide explains the repository as a tutorial, not as one final application snapshot. The `tut-001` through `tut-017` branches progressively build the system. The checked-out `main` branch has the same tree as `tut-012`; the newest implementation is on `tut-017`.

## What the application does

RAG means retrieval-augmented generation. Instead of asking an LLM to answer from its training alone, this application:

1. accepts a `.txt` or `.pdf` upload;
2. extracts and splits the file into text chunks;
3. saves project, file, and chunk records;
4. converts chunks into embedding vectors and stores them in a vector database;
5. converts a question into a vector and retrieves similar chunks;
6. places the retrieved chunks and question into a prompt;
7. sends that prompt to OpenAI or Cohere and returns the answer.

The main data flow is:

```text
HTTP upload
  -> file on disk + Asset record
  -> text extraction
  -> DataChunk records
  -> embedding provider
  -> Qdrant or pgvector
  -> semantic search
  -> localized RAG prompt
  -> generation provider
  -> JSON answer
```

Through branch 15, the long processing operations run inside the API process. Branches 16–17 move file processing and indexing to Celery workers.

## The 17 tutorial branches

There are 17 tutorial branch names but only 16 distinct snapshots: `tut-010` and `tut-011` point to the same commit (`4625a84`). `main` and `tut-012` use different commits but have identical file trees.

| Branch | Main lesson | What changes |
|---|---|---|
| `tut-001` | Project setup | Adds dependency and environment templates plus the initial course instructions. |
| `tut-002` | First FastAPI route | Creates `main.py`, the first HTTP endpoint, and a Postman collection. |
| `tut-003` | Routers and settings | Moves the endpoint into an `APIRouter` and loads `.env` values through settings. |
| `tut-004` | File upload architecture | Moves the app under `src/`; introduces routes, controllers, response signals, upload validation, and per-project file storage. |
| `tut-005` | File processing | Loads text/PDF files and splits their contents into chunks. |
| `tut-006` | MongoDB persistence | Adds Dockerized MongoDB, Motor, database schemas, projects, and chunk records. |
| `tut-007` | Assets and indexes | Adds asset records, Mongo indexes, project/file lookup, and a fuller processing endpoint. |
| `tut-008` | LLM provider layer | Adds a common LLM interface, OpenAI/Cohere providers, and a provider factory. |
| `tut-009` | Vector database layer | Adds the vector-store interface, Qdrant provider, and provider factory. |
| `tut-010` | Retrieval and generation | Adds NLP routes, semantic search, prompt templates, and generated RAG answers. |
| `tut-011` | Same snapshot as 010 | No code difference; both names point to commit `4625a84`. |
| `tut-012` | Checkpoint and fixes | Fixes prompt-template use and updates the tutorial documentation. This is the checked-out `main` tree. |
| `tut-013` | PostgreSQL migration | Replaces Mongo schemas/models with async SQLAlchemy models and Alembic migrations. |
| `tut-014` | pgvector | Adds a PostgreSQL vector provider, configurable vector backends, and improved chunking. |
| `tut-015` | Deployment and monitoring | Adds the production Docker stack, Nginx, systemd sample, GitHub Actions deployment, Prometheus, and Grafana. |
| `tut-016` | Celery workers | Adds RabbitMQ, Redis, Celery, Flower, and an asynchronous file-processing task. |
| `tut-017` | Workflows and task tracking | Adds indexing tasks, chained processing/indexing, scheduled cleanup, and database-backed task-execution records. |

Use a branch without checking it out destructively:

```powershell
git diff origin/tut-012 origin/tut-013
git show origin/tut-017:src/tasks/file_processing.py
```

## Application structure

### `src/main.py`

This is the composition root. It creates the FastAPI application, initializes shared resources at startup, places them on `request.app`, and includes the three routers.

On `main`/`tut-012`, startup creates:

- a Motor client for MongoDB;
- an OpenAI or Cohere generation client;
- an OpenAI or Cohere embedding client;
- a local Qdrant client;
- an English or Arabic template parser.

On `tut-017`, Motor is replaced by an async SQLAlchemy engine/session factory and the vector factory can create either Qdrant or pgvector. Prometheus middleware is also installed.

`base.base_router`, `data.data_router`, and `nlp.nlp_router` are included at the bottom. FastAPI combines each router's prefix with each handler path.

### `src/helpers/config.py`

`Settings` is the typed boundary around environment variables. It holds:

- application name/version;
- allowed MIME types, maximum upload size, and write chunk size;
- MongoDB settings through branch 12;
- PostgreSQL settings from branch 13;
- generation and embedding providers/models;
- vector backend, distance method, and vector size;
- prompt language;
- Celery broker, result backend, time limit, and worker settings from branch 16.

`get_settings()` creates a settings object from `.env`. In the current implementation it is not cached, so controllers and dependencies parse settings repeatedly.

### Routes: the HTTP layer

The route modules translate HTTP requests into calls to controllers/models and translate results into JSON responses.

| Method and path | Purpose |
|---|---|
| `GET /api/v1/` | Returns the configured application name and version. |
| `POST /api/v1/data/upload/{project_id}` | Validates and stores one uploaded file, then creates an asset record. |
| `POST /api/v1/data/process/{project_id}` | Extracts/chunks one file or all project files. On branches 16–17 it queues a Celery task. |
| `POST /api/v1/data/process-and-push/{project_id}` | Branch 17 only: queues the processing-then-indexing workflow. |
| `POST /api/v1/nlp/index/push/{project_id}` | Embeds stored chunks and writes them to the vector store. On branch 17 it queues a Celery task. |
| `GET /api/v1/nlp/index/info/{project_id}` | Returns vector collection/table information. |
| `POST /api/v1/nlp/index/search/{project_id}` | Embeds a query and returns the nearest stored chunks. |
| `POST /api/v1/nlp/index/answer/{project_id}` | Retrieves chunks, constructs the RAG prompt, and asks the generation model for an answer. |

FastAPI treats `ProcessRequest`, `PushRequest`, and `SearchRequest` as JSON request bodies because they inherit from Pydantic's `BaseModel`. It validates path parameters and body field types before calling a handler. `UploadFile` represents the multipart upload and exposes metadata plus asynchronous reads.

### Controllers: application operations

#### `BaseController`

Calculates the application asset directories, creates database/project directories when needed, and generates random filename prefixes. Other controllers inherit these filesystem helpers.

#### `ProjectController`

Maps a project ID to `assets/files/<project_id>`. Calling `get_project_path()` creates the directory as a side effect.

#### `DataController`

Checks the upload MIME type and reported size, removes most special characters from the original filename, and prefixes it with a random value to avoid collisions. The route then streams the upload to disk with `aiofiles`.

#### `ProcessController`

Selects `TextLoader` for `.txt` and `PyMuPDFLoader` for `.pdf`, loads LangChain document objects, and converts their text into smaller `Document` chunks. In later branches the simpler splitter accumulates newline-separated text until `chunk_size` characters have been reached.

The method receives `overlap_size`, but the current simple splitter does not use it. It is therefore a request field without an implemented effect.

#### `NLPController`

Coordinates the RAG pipeline:

- `create_collection_name()` gives each project/embedding size a vector collection;
- `index_into_vector_db()` embeds chunk text, creates the collection, and inserts text/vector/metadata records;
- `search_vector_db_collection()` embeds the question using query mode and performs nearest-neighbor search;
- `answer_rag_question()` retrieves chunks, renders the prompt templates, constructs provider-specific chat history, and generates the answer.

This controller depends on provider interfaces instead of importing one concrete LLM/vector database. That is what allows environment values to select OpenAI versus Cohere and Qdrant versus pgvector.

### Models and database schemas

The repository uses “model” to mean a persistence service and `db_schemes` to mean stored record definitions.

#### Branches 6–12: MongoDB

- `Project` contains the external project ID and timestamps.
- `Asset` describes an uploaded file and links it to a project.
- `DataChunk` stores chunk text, metadata, order, project ID, and asset ID.
- `ProjectModel`, `AssetModel`, and `ChunkModel` wrap Motor/Pydantic-Mongo collection operations and index creation.

MongoDB stores source metadata; Qdrant stores the searchable vectors and a copy of each chunk's text.

#### Branches 13–17: PostgreSQL

- SQLAlchemy tables replace Pydantic-Mongo schemas.
- integer primary keys and UUID public identifiers are added;
- foreign keys connect assets/chunks to projects;
- Alembic records schema changes;
- pgvector uses one dynamically created vector table per project/embedding size;
- branch 17 adds `celery_task_executions` for task state and arguments.

`RetrievedDocument` is not a database table. It is a Pydantic result shape containing `text` and similarity `score`.

### LLM providers

`LLMInterface` defines model selection, text generation, embedding, and prompt construction. `LLMProviderFactory.create()` returns the selected implementation.

`OpenAIProvider`:

- uses `chat.completions.create()` for generation;
- uses `embeddings.create()` for vectors;
- represents messages as `{role, content}`.

`CoHereProvider`:

- uses Cohere chat for generation;
- distinguishes search documents from search queries when embedding;
- represents chat history as `{role, text}`.

Both providers truncate inserted document text to `INPUT_DAFAULT_MAX_CHARACTERS` before it is placed in the generated-answer prompt. They do not truncate the embedding input in exactly the same way for every provider/version.

### Prompt templates

`TemplateParser` dynamically imports `stores.llm.templates.locales.<language>.<group>`. For RAG, the group is `rag` and the keys are:

- `system_prompt`: instructions for the assistant;
- `document_prompt`: wrapper for each retrieved chunk;
- `footer_prompt`: the user's question and answer marker.

English and Arabic versions exist. If the selected language or group file does not exist, the parser falls back to the default language.

### Vector providers

`VectorDBInterface` defines collection creation/deletion, batch insertion, collection information, and vector search. `VectorDBProviderFactory` selects an implementation.

`QdrantDBProvider` stores vectors and payloads in Qdrant collections. On `main`, it uses Qdrant's embedded local path mode, not the Qdrant Docker service.

`PGVectorProvider` creates a PostgreSQL table such as `collection_<embedding-size>_<project-id>`, stores vectors using the `vector` extension, and creates an HNSW index after the configured row threshold. Search converts distance into a descending similarity score.

### Celery processing in branches 16–17

The API no longer waits for file parsing and embedding:

- RabbitMQ carries task messages;
- Celery workers consume separate `file_processing` and `data_indexing` queues;
- Redis stores task results;
- Flower displays task activity;
- Celery Beat periodically runs maintenance;
- `process_and_push_workflow` chains file processing to vector indexing.

`get_setup_utils()` creates independent database, LLM, template, and vector resources inside each worker process. Every task disposes its engine/vector client in `finally`.

`IdempotencyManager` hashes task arguments and writes status records. In the present code, lookup also requires the Celery task ID, so two separate submissions with identical arguments are not deduplicated; it mainly protects retries that retain the same ID.

### Deployment and observability in branch 15+

The latest Docker Compose file runs FastAPI, Nginx, pgvector/PostgreSQL, Qdrant, Prometheus, Grafana, node-exporter, postgres-exporter, RabbitMQ, Redis, Celery worker/beat, and Flower.

`utils/metrics.py` counts requests and records latency by raw request path. The metrics endpoint is deliberately omitted from OpenAPI, although its hard-coded path is only obscurity, not access control.

The GitHub Actions example SSHes into a server on pushes to `develop`, pulls the branch, restarts a systemd service, and checks whether port 80 becomes available.

## Important behavior and defects

This section describes the code as it exists; these are not features promised by the tutorial.

### High impact

1. **The latest Docker image references a missing file.** `docker/minirag/Dockerfile` copies `docker/minirag/alembic.ini`, while branch 17 contains `docker/minirag/alembic.example.ini`. A clean image build cannot perform that copy until the filename or Dockerfile is corrected.

2. **The branch-17 upload response and processing lookup disagree.** Upload returns `asset_record.asset_id` as `file_id`, but the worker calls `get_asset_record(..., asset_name=file_id)`. Passing the returned value therefore searches a filename column using a numeric asset ID.

3. **The async Qdrant implementation is internally inconsistent on branches 14–17.** Several async methods call `is_collection_existed()` or `delete_collection()` without `await`, while `get_collection_info()` is synchronous but its caller awaits it. The Qdrant backend in those branches is not reliable as written.

4. **PostgreSQL shutdown is not awaited.** `AsyncEngine.dispose()` is called without `await` in `shutdown_span()`, so engine cleanup may not run before shutdown completes.

5. **Upload limits trust client metadata.** Validation checks `UploadFile.size` and `content_type`, but the write loop does not enforce a running byte limit or inspect file contents. False multipart metadata can bypass the intended boundary, while a missing size can cause the comparison itself to fail.

6. **There is no authentication or project authorization.** Anyone who can reach the API can upload, process, reset, search, or request answers for a project ID.

### Correctness and maintainability

1. `ProcessController.process_simpler_splitter()` uses `if len(current_chunk) >= 0`, which always appends a final chunk, even when it is empty.
2. The requested `overlap_size` is never applied by the simple splitter.
3. `CoHereProvider.embed_text()` compares a string value with an enum member, so query embeddings can be sent using document mode.
4. Provider `generate_text()` methods use a mutable default `chat_history=[]`; calls that omit the argument can share history.
5. `temperature if temperature else default` rejects a legitimate `0.0` temperature and silently substitutes the default.
6. Synchronous OpenAI, Cohere, Qdrant, and file-loader calls run inside async request handlers on `main`, which can block the event loop under concurrent load.
7. Branch-17 failure handling does not always update `celery_task_executions` to `FAILURE`; unexpected exceptions can leave a row marked `STARTED`.
8. Celery Beat runs cleanup every 10 seconds but passes a retention of 5 seconds, so task history is removed almost immediately.
9. pgvector's configured `DOT` mode maps to the L2 operator class, while search always uses the cosine-distance operator. Configuration and query behavior can disagree.
10. `list_all_collections()` searches for an exact `pgvector` name without a `%` wildcard, while actual collection names begin with `collection_`.
11. The metrics label uses the raw URL path. Project IDs therefore create unbounded Prometheus label cardinality.
12. Several Mongo imports remain in the PostgreSQL model files, showing incomplete cleanup after the migration.
13. `Settings` declares `OPENAI_API_KEY` twice and contains repeated `DAFAULT` misspellings that must match the environment templates exactly.
14. Search limits and chunk sizes are typed but have no positive upper/lower constraints.
15. Creating or looking up some resources has side effects: project lookup may create a database row, and path lookup creates a directory.

## What is good about the design

- The tutorial grows in small, inspectable snapshots.
- Routes, controllers, persistence models, providers, and templates have recognizable responsibilities.
- Uploaded filenames are sanitized and randomized before being joined to the project path.
- Large uploads are streamed to disk rather than read into one in-memory byte string.
- Project/asset/chunk relationships are explicit in the PostgreSQL version.
- Provider factories let the same orchestration code use different LLM and vector backends.
- RAG prompts explicitly tell the model to answer from retrieved documents.
- Long processing is moved out of API requests in the later branches.
- Database migrations, health checks, monitoring, queues, and worker cleanup are introduced rather than hidden.

## How to study the project

Read it in these passes:

1. `tut-002`–`tut-004`: FastAPI application, router, settings, and upload request.
2. `tut-005`–`tut-007`: filesystem processing and Mongo persistence.
3. `tut-008`–`tut-012`: providers, embeddings, Qdrant, retrieval, and prompt generation.
4. `tut-013`–`tut-014`: SQLAlchemy/Alembic migration and pgvector.
5. `tut-015`–`tut-017`: deployment, metrics, queues, task workflows, and idempotency records.

For each pass, start at the route decorator, follow arguments into the controller, follow database calls into the model/schema, and then return to the response. This avoids reading provider abstractions before seeing why the application needs them.

## Scope of these comments

The historical branches were not rewritten. Adding line-by-line comments to every snapshot would duplicate explanations and make branch comparisons harder. This file comments each responsibility, data flow, endpoint, branch change, and important defect in one place; source comments should be reserved for non-obvious constraints and reasons that the code itself cannot express.
