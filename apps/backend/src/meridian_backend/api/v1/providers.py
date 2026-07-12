from __future__ import annotations

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlmodel import Session

from meridian_backend.db.session import get_session
from meridian_backend.domain.schemas.market_data import (
    CacheStatsSchema,
    ProviderConfigurationUpdate,
    ProviderStatusSchema,
)
from meridian_backend.domain.services import market_data_service
from meridian_backend.providers.alpha_vantage import AlphaVantageProvider
from meridian_backend.providers.base import ProviderError

router = APIRouter(prefix="/providers", tags=["providers"])


class ConnectionTestResult(BaseModel):
    ok: bool
    message: str


@router.get("", response_model=list[ProviderStatusSchema])
def list_providers_route(session: Session = Depends(get_session)) -> list[ProviderStatusSchema]:
    return market_data_service.get_provider_statuses(session)


@router.put(
    "/{provider_name}/configuration",
    response_model=ProviderStatusSchema,
)
def update_provider_configuration_route(
    provider_name: str,
    payload: ProviderConfigurationUpdate,
    session: Session = Depends(get_session),
) -> ProviderStatusSchema:
    market_data_service.set_configuration(
        session, provider_name, api_key=payload.api_key, enabled=payload.enabled
    )
    statuses = market_data_service.get_provider_statuses(session)
    return next(s for s in statuses if s.provider_name == provider_name)


@router.post("/{provider_name}/test", response_model=ConnectionTestResult)
def test_provider_connection_route(
    provider_name: str, session: Session = Depends(get_session)
) -> ConnectionTestResult:
    config = market_data_service.get_configuration(session, provider_name)
    if config is None or not config.api_key:
        return ConnectionTestResult(ok=False, message="No API key configured.")

    if provider_name == market_data_service.REAL_PROVIDER_NAME:
        provider = AlphaVantageProvider(api_key=config.api_key)
        try:
            provider.get_latest_quote("IBM", "USD")
        except ProviderError as exc:
            return ConnectionTestResult(ok=False, message=str(exc))
        return ConnectionTestResult(ok=True, message="Connection successful.")

    return ConnectionTestResult(ok=False, message=f"Unknown provider '{provider_name}'.")


@router.get("/cache/stats", response_model=CacheStatsSchema)
def cache_stats_route(session: Session = Depends(get_session)) -> CacheStatsSchema:
    return market_data_service.get_cache_stats(session)


class ClearCacheResult(BaseModel):
    cleared: int


@router.post("/cache/clear", response_model=ClearCacheResult)
def clear_cache_route(session: Session = Depends(get_session)) -> ClearCacheResult:
    cleared = market_data_service.clear_cache(session)
    return ClearCacheResult(cleared=cleared)
