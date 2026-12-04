from fastapi import APIRouter

from creatorflow.api.routes import health, images

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(images.router)
