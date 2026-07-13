"""Pure, typed, I/O-free quantitative library (CLAUDE.md Phase 4). No function in this
package touches the database, a provider, or the network — callers (analysis_service,
decision_engine) fetch data first and pass plain arrays in. Every function validates its
inputs and returns `NotComputable(reason, missing)` instead of a number when the inputs
don't support a real answer (CLAUDE.md §1/§6: never fabricate).

Conventions (see docs/QUANT_MODELS.md for the full write-up):
- Returns are simple returns `(p1 - p0) / p0` unless a function name says "log".
- Drawdown / max drawdown are <= 0 (a decline is negative).
- Historical VaR / Expected Shortfall are <= 0 (the loss end of the return distribution).
- HHI is on the 0-1 scale (sum of squared fractional weights), not 0-10,000.
"""

from meridian_backend.quant.types import NotComputable

__all__ = ["NotComputable"]
