from __future__ import annotations

from pydantic import BaseModel


class GlossaryEntry(BaseModel):
    term_id: str
    category: str
    """One of "returns" / "risk" / "indicators" / "portfolio" / "decisions"."""
    formula: str | None = None
