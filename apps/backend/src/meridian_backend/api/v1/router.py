from fastapi import APIRouter

from meridian_backend.api.v1 import setup, system

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(setup.router)
