from typing import cast

from fastapi import APIRouter, Request, status
from fastapi.responses import JSONResponse
from sqlalchemy.ext.asyncio import AsyncEngine

from creatorflow.core.config import Settings
from creatorflow.db.health import check_database_connection

router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@router.get(
    "/ready",
    responses={
        503: {"description": "Service is not ready"},
    },
)
async def readiness(request: Request) -> JSONResponse:
    settings = cast(Settings, request.app.state.settings)

    if not settings.db_enabled:
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ready",
                "database": "disabled",
            },
        )

    engine = cast(
        AsyncEngine | None,
        request.app.state.engine,
    )

    if engine is not None and await check_database_connection(engine):
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "ready",
                "database": "ok",
            },
        )

    return JSONResponse(
        status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        content={
            "status": "not_ready",
            "database": "unavailable",
        },
    )
