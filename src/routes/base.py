"""Small API endpoints that do not belong to data or NLP workflows."""

from fastapi import FastAPI, APIRouter, Depends
import os
from helpers.config import get_settings, Settings

# A router groups related endpoints. ``main.py`` later attaches this router to
# the main FastAPI application.
base_router = APIRouter(
    prefix="/api/v1",
    tags=["api_v1"],
)

@base_router.get("/")
async def welcome(app_settings: Settings = Depends(get_settings)):
    """Return identifying values loaded from the environment.

    ``Depends`` asks FastAPI to call ``get_settings`` and inject the resulting
    Settings object before this function runs.
    """

    # Copying these values into a dictionary makes FastAPI serialize them as
    # a JSON object in the HTTP response.
    app_name = app_settings.APP_NAME
    app_version = app_settings.APP_VERSION

    return {
        "app_name": app_name,
        "app_version": app_version,
    }
