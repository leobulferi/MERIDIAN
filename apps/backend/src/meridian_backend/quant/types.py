"""The one shared shape every quant function can return instead of a number."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class NotComputable:
    """A typed "not computable" result — CLAUDE.md §6: return this instead of a fake
    number when inputs are missing, too short, or otherwise unusable. Every quant
    function's return type is written explicitly as `float | NotComputable`,
    `list[float] | NotComputable`, etc. at each call site.
    """

    reason: str
    missing: list[str] = field(default_factory=list)
