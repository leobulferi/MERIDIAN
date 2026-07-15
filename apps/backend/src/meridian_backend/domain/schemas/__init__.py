"""Pydantic API schemas, split by domain area. Never table models — see CLAUDE.md §4."""

from __future__ import annotations

from meridian_backend.domain.schemas.analysis import (
    ConcentrationMetrics,
    CorrelationCluster,
    GoalDistance,
    NotComputableItem,
    PerformanceSinceInception,
    PortfolioAnalysis,
    PositionDiagnostic,
    RiskMetrics,
)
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
from meridian_backend.domain.schemas.decision import (
    DecisionConfidenceSchema,
    DecisionRead,
    EvidenceItemSchema,
    GenerateDecisionsResponse,
    UnsupportedInstrument,
)
from meridian_backend.domain.schemas.glossary import GlossaryEntry
from meridian_backend.domain.schemas.instrument import (
    InstrumentCreate,
    InstrumentIdentifierRead,
    InstrumentRead,
)
from meridian_backend.domain.schemas.market_data import (
    CacheStatsSchema,
    GainerSchema,
    GainersResponseSchema,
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
    "ConcentrationMetrics",
    "CorrelationCluster",
    "CsvImportReport",
    "CsvPreviewResponse",
    "CsvRowResult",
    "CurrencyAmount",
    "DashboardResponse",
    "DatabaseStatus",
    "DecisionConfidenceSchema",
    "DecisionRead",
    "DiagnosticsResponse",
    "EvidenceItemSchema",
    "FinancialProfileRead",
    "FinancialProfileUpdate",
    "FinancialProfileWithSummary",
    "GainerSchema",
    "GainersResponseSchema",
    "GenerateDecisionsResponse",
    "GlossaryEntry",
    "GoalCreate",
    "GoalDistance",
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
    "NotComputableItem",
    "OhlcvBarSchema",
    "Page",
    "PerformanceSinceInception",
    "PortfolioAnalysis",
    "PortfolioCreate",
    "PortfolioRead",
    "PortfolioUpdate",
    "PositionCreate",
    "PositionDiagnostic",
    "PositionRead",
    "PositionUpdate",
    "PositionValuation",
    "ProfileInconsistency",
    "ProfileSummary",
    "ProviderConfigurationUpdate",
    "ProviderStatusSchema",
    "ProvenanceSchema",
    "QuoteSchema",
    "RiskMetrics",
    "TransactionCreate",
    "TransactionRead",
    "UnsupportedInstrument",
    "UserSettingsRead",
    "UserSettingsUpdate",
]
