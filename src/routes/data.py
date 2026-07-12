"""HTTP endpoints for uploading files and turning them into text chunks."""

from fastapi import FastAPI, APIRouter, Depends, UploadFile, status, Request
from fastapi.responses import JSONResponse
import os
from helpers.config import get_settings, Settings
from controllers import DataController, ProjectController, ProcessController
import aiofiles
from models import ResponseSignal
import logging
from .schemes.data import ProcessRequest
from models.ProjectModel import ProjectModel
from models.ChunkModel import ChunkModel
from models.AssetModel import AssetModel
from models.db_schemes import DataChunk, Asset
from models.enums.AssetTypeEnum import AssetTypeEnum

# Use Uvicorn's logger so messages appear beside normal server request logs.
logger = logging.getLogger('uvicorn.error')

# Every path in this module starts with /api/v1/data. Tags group the endpoints
# in FastAPI's generated /docs page.
data_router = APIRouter(
    prefix="/api/v1/data",
    tags=["api_v1", "data"],
)

@data_router.post("/upload/{project_id}")
async def upload_data(request: Request, project_id: str, file: UploadFile,
                      app_settings: Settings = Depends(get_settings)):
    """Validate, save, and register one uploaded file for a project.

    The file itself is stored under ``assets/files/<project_id>``. MongoDB only
    stores metadata such as the generated filename and byte size. Validation or
    disk-write failures return HTTP 400 with a machine-readable signal.
    """
    
    # ``request.app.db_client`` was created once by main.py's startup hook.
    # The model wraps the MongoDB collection used by this request.
    project_model = await ProjectModel.create_instance(
        db_client=request.app.db_client
    )

    # Uploading to a new project ID creates its project record automatically.
    project = await project_model.get_project_or_create_one(
        project_id=project_id
    )

    # Validate metadata before opening a destination file.
    data_controller = DataController()

    is_valid, result_signal = data_controller.validate_uploaded_file(file=file)

    # JSONResponse is used explicitly because this branch needs a non-200
    # status code as well as the response signal.
    if not is_valid:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": result_signal
            }
        )

    # Ensure the project directory exists. ``generate_unique_filepath`` also
    # asks for this path; this first call is therefore redundant but harmless.
    project_dir_path = ProjectController().get_project_path(project_id=project_id)
    file_path, file_id = data_controller.generate_unique_filepath(
        orig_file_name=file.filename,
        project_id=project_id
    )

    try:
        # Read and write in small pieces. This avoids loading an entire large
        # upload into Python memory at once.
        async with aiofiles.open(file_path, "wb") as f:
            while chunk := await file.read(app_settings.FILE_DEFAULT_CHUNK_SIZE):
                await f.write(chunk)
    except Exception as e:

        logger.error(f"Error while uploading file: {e}")

        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.FILE_UPLOAD_FAILED.value
            }
        )

    # The file is now on disk. Store a lightweight Asset record so later
    # processing requests can discover it.
    asset_model = await AssetModel.create_instance(
        db_client=request.app.db_client
    )

    # ``asset_name`` is the randomized on-disk filename, while ``asset_size``
    # is measured after writing instead of trusting upload metadata.
    asset_resource = Asset(
        asset_project_id=project.id,
        asset_type=AssetTypeEnum.FILE.value,
        asset_name=file_id,
        asset_size=os.path.getsize(file_path)
    )

    asset_record = await asset_model.create_asset(asset=asset_resource)

    # Return MongoDB's asset ID. Note that the processing request itself looks
    # up an asset by its generated filename (``asset_name``).
    return JSONResponse(
            content={
                "signal": ResponseSignal.FILE_UPLOAD_SUCCESS.value,
                "file_id": str(asset_record.id),
            }
        )

@data_router.post("/process/{project_id}")
async def process_endpoint(request: Request, project_id: str, process_request: ProcessRequest):
    """Extract text, split it, and store chunks for one or all project files.

    Supplying ``file_id`` limits processing to one generated filename. Omitting
    it processes every file asset. ``do_reset=1`` removes the project's old
    chunks first; it does not delete the uploaded source files.
    """

    # Copy validated request fields into local names used throughout the flow.
    chunk_size = process_request.chunk_size
    overlap_size = process_request.overlap_size
    do_reset = process_request.do_reset

    # Resolve the external project ID to the MongoDB project document.
    project_model = await ProjectModel.create_instance(
        db_client=request.app.db_client
    )

    project = await project_model.get_project_or_create_one(
        project_id=project_id
    )

    asset_model = await AssetModel.create_instance(
            db_client=request.app.db_client
        )

    # Build a mapping of ``asset database ID -> generated disk filename``.
    # Each new DataChunk stores the asset ID as its parent reference.
    project_files_ids = {}
    if process_request.file_id:
        # A supplied file ID means "process only this asset".
        asset_record = await asset_model.get_asset_record(
            asset_project_id=project.id,
            asset_name=process_request.file_id
        )

        if asset_record is None:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.FILE_ID_ERROR.value,
                }
            )

        project_files_ids = {
            asset_record.id: asset_record.asset_name
        }
    
    else:
        # No file ID means "process every uploaded file in this project".
        project_files = await asset_model.get_all_project_assets(
            asset_project_id=project.id,
            asset_type=AssetTypeEnum.FILE.value,
        )

        project_files_ids = {
            record.id: record.asset_name
            for record in project_files
        }

    # Continuing with no files would report a misleading success with zero
    # chunks, so stop early with a clear signal.
    if len(project_files_ids) == 0:
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "signal": ResponseSignal.NO_FILES_ERROR.value,
            }
        )
    
    # The controller knows how to choose loaders and split extracted text.
    process_controller = ProcessController(project_id=project_id)

    no_records = 0
    no_files = 0

    chunk_model = await ChunkModel.create_instance(
                        db_client=request.app.db_client
                    )

    # Reset is intentionally project-wide, even when only one file was chosen.
    if do_reset == 1:
        _ = await chunk_model.delete_chunks_by_project_id(
            project_id=project.id
        )

    for asset_id, file_id in project_files_ids.items():
        # Loaders return LangChain Document objects containing text + metadata.
        file_content = process_controller.get_file_content(file_id=file_id)

        if file_content is None:
            logger.error(f"Error while processing file: {file_id}")
            continue

        # Split large documents into overlapping pieces suitable for embeddings.
        file_chunks = process_controller.process_file_content(
            file_content=file_content,
            file_id=file_id,
            chunk_size=chunk_size,
            overlap_size=overlap_size
        )

        if file_chunks is None or len(file_chunks) == 0:
            return JSONResponse(
                status_code=status.HTTP_400_BAD_REQUEST,
                content={
                    "signal": ResponseSignal.PROCESSING_FAILED.value
                }
            )

        # Convert transient LangChain documents into persistent MongoDB models.
        # ``chunk_order`` starts at 1 to make human inspection easier.
        file_chunks_records = [
            DataChunk(
                chunk_text=chunk.page_content,
                chunk_metadata=chunk.metadata,
                chunk_order=i+1,
                chunk_project_id=project.id,
                chunk_asset_id=asset_id
            )
            for i, chunk in enumerate(file_chunks)
        ]

        # MongoDB insertion is batched inside ChunkModel.
        no_records += await chunk_model.insert_many_chunks(chunks=file_chunks_records)
        no_files += 1

    # FastAPI serializes the dictionary and uses HTTP 200 by default.
    return JSONResponse(
        content={
            "signal": ResponseSignal.PROCESSING_SUCCESS.value,
            "inserted_chunks": no_records,
            "processed_files": no_files
        }
    )
