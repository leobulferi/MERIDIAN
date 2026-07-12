"""Position valuation with real market prices (CLAUDE.md Phase 3 §11). Every result is
either a real number backed by `Provenance`, or `None` with `not_computable_reason` —
never a fabricated price. Positions without a ticker identifier (manually entered without
one, or CSV-imported without one) are honestly reported as not computable, not silently
skipped or defaulted to cost.
"""

from __future__ import annotations

from sqlmodel import Session

from meridian_backend.domain.models import CapabilityStatus, Position
from meridian_backend.domain.schemas.position import PositionValuation
from meridian_backend.domain.services import instrument_service, market_data_service
from meridian_backend.errors import DomainError

_VALUATION_CAPABLE = {CapabilityStatus.FULL, CapabilityStatus.PARTIAL}


def value_position(session: Session, position: Position) -> PositionValuation:
    instrument = instrument_service.get_instrument(session, position.instrument_id)
    if instrument.capability_status not in _VALUATION_CAPABLE:
        return PositionValuation(
            not_computable_reason=f"unsupported_asset_class: '{instrument.asset_class.value}' "
            "is not yet analyzed for market pricing in v0.1 (data-only/unsupported "
            "capability)."
        )

    ticker = instrument_service.get_ticker_symbol(session, position.instrument_id)
    if ticker is None:
        return PositionValuation(
            not_computable_reason="no_ticker: this instrument has no ticker symbol on file, "
            "so it cannot be looked up in market data."
        )

    try:
        quote = market_data_service.get_quote(session, ticker, position.currency)
    except DomainError:
        return PositionValuation(
            not_computable_reason="no_market_data: no price is available for this symbol "
            "from any provider, cache, or the demo universe."
        )

    market_value = position.quantity * quote.price
    cost_basis = position.quantity * position.avg_cost
    unrealized_pnl = market_value - cost_basis
    unrealized_pnl_pct = (unrealized_pnl / cost_basis * 100) if cost_basis else None

    return PositionValuation(
        market_price=quote.price,
        market_value=market_value,
        unrealized_pnl=unrealized_pnl,
        unrealized_pnl_pct=unrealized_pnl_pct,
        provenance=quote.provenance,
    )
