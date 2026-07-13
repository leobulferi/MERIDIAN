"""Portfolio analysis output (CLAUDE.md Phase 4 §6/§7). Every numeric block follows the
same never-fabricate shape used since Phase 3's `PositionValuation`: a value, or `None`
with a `not_computable_reason`, never a value silently substituted for a missing one.
"""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel

from meridian_backend.domain.schemas.dashboard import AllocationSlice


class PerformanceSinceInception(BaseModel):
    method: str
    """Always "money_weighted_xirr" in v0.1 — see docs/QUANT_MODELS.md for the exact
    cash-flow convention."""
    annualized_return_pct: float | None = None
    not_computable_reason: str | None = None


class RiskMetrics(BaseModel):
    window_days: int
    positions_covered: int
    positions_excluded: int
    volatility_pct: float | None = None
    sharpe: float | None = None
    sortino: float | None = None
    calmar: float | None = None
    max_drawdown_pct: float | None = None
    historical_var_95_pct: float | None = None
    expected_shortfall_95_pct: float | None = None
    not_computable_reason: str | None = None


class ConcentrationMetrics(BaseModel):
    top_n: int
    top_n_weight_pct: float | None = None
    hhi: float | None = None
    not_computable_reason: str | None = None


class CorrelationCluster(BaseModel):
    members: list[str]


class GoalDistance(BaseModel):
    goal_id: int
    name: str
    target_amount: float
    target_date: str | None
    projected_value: float | None = None
    assumed_annual_return_pct: float
    status: str | None = None
    """One of "on_track" / "behind" / "ahead", or null if not computable."""
    gap_amount: float | None = None
    not_computable_reason: str | None = None


class PositionDiagnostic(BaseModel):
    position_id: int
    instrument_name: str
    weight_pct: float | None = None
    volatility_pct: float | None = None
    not_computable_reason: str | None = None


class NotComputableItem(BaseModel):
    metric: str
    reason: str


class PortfolioAnalysis(BaseModel):
    portfolio_id: int
    generated_at: datetime
    data_quality_score: float | None
    data_quality_label: str
    """One of "good" / "degraded" / "poor" / "unknown"."""
    performance_since_inception: PerformanceSinceInception
    allocation_by_asset_class: list[AllocationSlice]
    concentration: ConcentrationMetrics
    correlation_clusters: list[CorrelationCluster]
    risk: RiskMetrics
    goal_distance: list[GoalDistance]
    positions: list[PositionDiagnostic]
    not_computable: list[NotComputableItem]
