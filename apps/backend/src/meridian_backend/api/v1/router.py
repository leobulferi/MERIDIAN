from fastapi import APIRouter

from meridian_backend.api.v1 import (
    csv_import,
    decisions,
    demo,
    glossary,
    goals,
    instruments,
    market_data,
    portfolios,
    positions,
    providers,
    setup,
    system,
    transactions,
)

api_router = APIRouter()
api_router.include_router(system.router)
api_router.include_router(setup.router)
api_router.include_router(goals.router)
api_router.include_router(portfolios.router)
api_router.include_router(portfolios.account_router)
api_router.include_router(instruments.router)
api_router.include_router(positions.router)
api_router.include_router(transactions.router)
api_router.include_router(csv_import.router)
api_router.include_router(demo.router)
api_router.include_router(market_data.router)
api_router.include_router(providers.router)
api_router.include_router(decisions.router)
api_router.include_router(glossary.router)
