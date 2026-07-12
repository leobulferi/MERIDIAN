"""Seeds/resets the committed DEMO portfolio from `data/demo/portfolio_seed.json`, always
built through the normal transaction-recording path (`record_transaction`) so its cost
basis and cash balance are exactly as consistent as any real user's data — never a
hand-faked snapshot (CLAUDE.md §1).

Deliberately does not seed a `Goal`: goals belong to the shared single-user
`FinancialProfile` (CLAUDE.md §9), not to a specific portfolio, so a demo-seeded goal
would either mix unlabeled demo data into the real user's goal list or duplicate on every
reset (both tried during Phase 2 manual verification and rejected — see
docs/IMPLEMENTATION_PLAN.md).
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

from sqlmodel import Session, select

from meridian_backend.config import ROOT_DIR
from meridian_backend.domain.models import AssetClass, Portfolio
from meridian_backend.domain.repository import get_or_create_user
from meridian_backend.domain.schemas.portfolio import AccountCreate, PortfolioCreate
from meridian_backend.domain.schemas.transaction import TransactionCreate
from meridian_backend.domain.services.instrument_service import find_or_create_instrument
from meridian_backend.domain.services.portfolio_service import (
    create_account,
    create_portfolio,
    delete_portfolio,
)
from meridian_backend.domain.services.transaction_service import record_transaction

SEED_FILE = ROOT_DIR / "data" / "demo" / "portfolio_seed.json"


def _find_demo_portfolio(session: Session) -> Portfolio | None:
    user = get_or_create_user(session)
    return session.exec(
        select(Portfolio).where(
            Portfolio.user_id == user.id,
            Portfolio.is_demo.is_(True),  # type: ignore[attr-defined]
        )
    ).first()


def reset_demo_data(session: Session) -> Portfolio:
    existing = _find_demo_portfolio(session)
    if existing is not None:
        delete_portfolio(session, existing.id, force=True)  # type: ignore[arg-type]

    seed = json.loads(Path(SEED_FILE).read_text(encoding="utf-8"))

    portfolio = create_portfolio(
        session,
        PortfolioCreate(name=seed["portfolio_name"], base_currency=seed["base_currency"]),
        is_demo=True,
    )
    account = create_account(
        session,
        portfolio.id,  # type: ignore[arg-type]
        AccountCreate(**seed["account"]),
    )

    for raw_txn in seed["transactions"]:
        txn_data = dict(raw_txn)
        txn_data["account_id"] = account.id
        txn_data["transacted_at"] = date.fromisoformat(txn_data["transacted_at"])

        if txn_data["type"] in ("buy", "sell"):
            instrument = find_or_create_instrument(
                session,
                name=txn_data.pop("instrument_name"),
                asset_class=AssetClass(txn_data.pop("asset_class")),
                currency=txn_data.get("currency", "EUR"),
                ticker=txn_data.pop("ticker", None),
                isin=txn_data.pop("isin", None),
            )
            session.flush()
            txn_data["instrument_id"] = instrument.id

        record_transaction(session, TransactionCreate(**txn_data))

    return portfolio


def ensure_demo_seeded(session: Session) -> Portfolio:
    """Idempotent: seeds only if no demo portfolio exists yet. Used to lazily seed on
    first dashboard/portfolio-list access rather than requiring a manual script run.
    """
    existing = _find_demo_portfolio(session)
    if existing is not None:
        return existing
    return reset_demo_data(session)
