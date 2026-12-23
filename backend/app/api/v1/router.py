from fastapi import APIRouter

from app.api.v1.endpoints import (
    assistant,
    auth,
    crop_health,
    crop_planner,
    economics,
    market,
    meta,
    resources,
    risk,
    schemes,
    selling,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(meta.router)
api_router.include_router(auth.router)
api_router.include_router(crop_planner.router)
api_router.include_router(market.router)
api_router.include_router(crop_health.router)
api_router.include_router(economics.router)
api_router.include_router(selling.router)
api_router.include_router(risk.router)
api_router.include_router(resources.router)
api_router.include_router(schemes.router)
api_router.include_router(assistant.router)

