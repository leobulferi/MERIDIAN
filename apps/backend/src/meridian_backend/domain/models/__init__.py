"""SQLModel table models, split by domain area (one module per concept) rather than a
single growing file. Every submodule is imported here so its tables register on
`SQLModel.metadata` for Alembic autogenerate/`alembic/env.py`'s `import ... as _models`,
and so callers can keep writing `from meridian_backend.domain.models import X`.
"""

from __future__ import annotations

from meridian_backend.domain.models.core import (
    ALLOWED_CURRENCIES,
    AuditEvent,
    Language,
    Theme,
    User,
    UserSettings,
    utcnow,
)
from meridian_backend.domain.models.decision import (
    Decision,
    DecisionAction,
    DecisionEvidence,
    EvidenceKind,
)
from meridian_backend.domain.models.instrument import (
    ASSET_CLASS_CAPABILITY,
    AssetClass,
    CapabilityStatus,
    IdentifierType,
    Instrument,
    InstrumentIdentifier,
)
from meridian_backend.domain.models.market_data import (
    MarketDataPoint,
    MarketDataType,
    ProviderConfiguration,
    ProviderHealth,
    ProviderStatus,
)
from meridian_backend.domain.models.portfolio import Account, Portfolio
from meridian_backend.domain.models.position import Position
from meridian_backend.domain.models.profile import (
    ComplexityPreference,
    DrawdownReaction,
    EmploymentStability,
    ExperienceLevel,
    FinancialProfile,
    Goal,
    LossTolerance,
    RiskLevel,
)
from meridian_backend.domain.models.transaction import CashBalance, Transaction, TransactionType

__all__ = [
    "ALLOWED_CURRENCIES",
    "ASSET_CLASS_CAPABILITY",
    "Account",
    "AssetClass",
    "AuditEvent",
    "CapabilityStatus",
    "CashBalance",
    "ComplexityPreference",
    "Decision",
    "DecisionAction",
    "DecisionEvidence",
    "DrawdownReaction",
    "EmploymentStability",
    "EvidenceKind",
    "ExperienceLevel",
    "FinancialProfile",
    "Goal",
    "IdentifierType",
    "Instrument",
    "InstrumentIdentifier",
    "Language",
    "LossTolerance",
    "MarketDataPoint",
    "MarketDataType",
    "Portfolio",
    "Position",
    "ProviderConfiguration",
    "ProviderHealth",
    "ProviderStatus",
    "RiskLevel",
    "Theme",
    "Transaction",
    "TransactionType",
    "User",
    "UserSettings",
    "utcnow",
]
