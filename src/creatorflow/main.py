from fastapi import FastAPI
from contextlib import asynccontextmanager
import os
import logging

from creatorflow.api.exception_handlers import register_exception_handlers
from creatorflow.api.router import api_router
from creatorflow.core.config import Settings

logger = logging.getLogger("uvicorn.info")

@asynccontextmanager
async def lifespan(app: FastAPI):
    external_port = os.getenv("EXTERNAL_PORT", "8000")
    logger.info(f"Swagger UI: http://localhost:{external_port}/docs")
    yield
    

def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    app = FastAPI(
        title=settings.app_name, version=settings.app_version, debug=settings.debug, lifespan=lifespan
    )

    app.include_router(api_router)

    register_exception_handlers(app)

    return app
