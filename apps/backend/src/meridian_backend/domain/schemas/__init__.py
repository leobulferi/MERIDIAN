"""Pydantic API schemas, split by domain area. Never table models — see CLAUDE.md §4."""

from __future__ import annotations

from meridian_backend.domain.schemas.core import (
    ComponentStatus,
    DatabaseStatus,
    DiagnosticsResponse,
    HealthResponse,
    NetworkUrls,
    UserSettingsRead,
    UserSettingsUpdate,
)
from meridian_backend.domain.schemas.csv_import import (
    CSV_TARGET_FIELDS,
    CsvImportReport,
    CsvPreviewResponse,
    CsvRowResult,
)
from meridian_backend.domain.schemas.dashboard import (
    AllocationSlice,
    CurrencyAmount,
    DashboardResponse,
    GoalProgress,
)
from meridian_backend.domain.schemas.instrument import (
    InstrumentCreate,
    InstrumentIdentifierRead,
    InstrumentRead,
)
from meridian_backend.domain.schemas.market_data import (
    CacheStatsSchema,
    HistorySchema,
    InstrumentSearchResultSchema,
    OhlcvBarSchema,
    ProvenanceSchema,
    ProviderConfigurationUpdate,
    ProviderStatusSchema,
    QuoteSchema,
)
from meridian_backend.domain.schemas.pagination import Page
from meridian_backend.domain.schemas.portfolio import (
    AccountCreate,
    AccountRead,
    AccountUpdate,
    PortfolioCreate,
    PortfolioRead,
    PortfolioUpdate,
)
from meridian_backend.domain.schemas.position import (
    PositionCreate,
    PositionRead,
    PositionUpdate,
    PositionValuation,
)
from meridian_backend.domain.schemas.profile import (
    FinancialProfileRead,
    FinancialProfileUpdate,
    FinancialProfileWithSummary,
    GoalCreate,
    GoalRead,
    GoalUpdate,
    ProfileInconsistency,
    ProfileSummary,
)
from meridian_backend.domain.schemas.transaction import TransactionCreate, TransactionRead

__all__ = [
    "CSV_TARGET_FIELDS",
    "AccountCreate",
    "AccountRead",
    "AccountUpdate",
    "AllocationSlice",
    "CacheStatsSchema",
    "ComponentStatus",
    "CsvImportReport",
    "CsvPreviewResponse",
    "CsvRowResult",
    "CurrencyAmount",
    "DashboardResponse",
    "DatabaseStatus",
    "DiagnosticsResponse",
    "FinancialProfileRead",
    "FinancialProfileUpdate",
    "FinancialProfileWithSummary",
    "GoalCreate",
    "GoalProgress",
    "GoalRead",
    "GoalUpdate",
    "HealthResponse",
    "HistorySchema",
    "InstrumentCreate",
    "InstrumentIdentifierRead",
    "InstrumentRead",
    "InstrumentSearchResultSchema",
    "NetworkUrls",
    "OhlcvBarSchema",
    "Page",
    "PortfolioCreate",
    "PortfolioRead",
    "PortfolioUpdate",
    "PositionCreate",
    "PositionRead",
    "PositionUpdate",
    "PositionValuation",
    "ProfileInconsistency",
    "ProfileSummary",
    "ProviderConfigurationUpdate",
    "ProviderStatusSchema",
    "ProvenanceSchema",
    "QuoteSchema",
    "TransactionCreate",
    "TransactionRead",
    "UserSettingsRead",
    "UserSettingsUpdate",
]
