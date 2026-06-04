from fastapi import APIRouter
from app.api.v1.endpoints import simulations, ai, system, environment

api_router = APIRouter()

api_router.include_router(simulations.router, prefix="/simulations", tags=["simulations"])
api_router.include_router(ai.router, prefix="/ai", tags=["ai"])
api_router.include_router(system.router, prefix="/system", tags=["system"])
api_router.include_router(environment.router, prefix="/environment", tags=["environment"])
