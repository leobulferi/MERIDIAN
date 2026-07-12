"""CLI entrypoint for `scripts/reset_demo.sh`: `python -m meridian_backend.demo_reset`."""

from __future__ import annotations

from sqlmodel import Session

from meridian_backend.db.session import get_engine
from meridian_backend.domain.services.demo_service import reset_demo_data


def main() -> None:
    with Session(get_engine()) as session:
        portfolio = reset_demo_data(session)
        # Read attributes while the session is still open — outside the `with` block
        # they'd be expired and trigger a DetachedInstanceError on access.
        name, portfolio_id = portfolio.name, portfolio.id
    print(f"Demo portfolio reset: '{name}' (id={portfolio_id}).")


if __name__ == "__main__":
    main()
