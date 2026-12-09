import logging
import os
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from creatorflow.api.exception_handlers import register_exception_handlers
from creatorflow.api.router import api_router
from creatorflow.core.config import Settings
from creatorflow.db.session import create_engine, create_session_factory

logger = logging.getLogger("uvicorn.info")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    external_port = os.getenv("EXTERNAL_PORT", "8000")
    logger.info(f"Swagger UI: http://localhost:{external_port}/docs")
    app.state.engine = None
    app.state.session_factory = None
    try:
        if app.state.settings.db_enabled:
            app.state.engine = create_engine(app.state.settings)
            app.state.session_factory = create_session_factory(app.state.engine)
        yield
    finally:
        if app.state.engine is not None:
            await app.state.engine.dispose()


def create_app(settings: Settings | None = None) -> FastAPI:
    if settings is None:
        settings = Settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        debug=settings.debug,
        lifespan=lifespan,
    )

    app.state.settings = settings

    app.include_router(api_router)

    register_exception_handlers(app)

    return app
