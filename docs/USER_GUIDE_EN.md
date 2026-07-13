# Meridian — User Guide (English)

Meridian is a local-first investment decision assistant that runs on your own Mac. It
never trades for you — it helps you understand what you hold, and suggests what to
consider doing about it, with full transparency about where every number comes from.

_Italiano: vedi `docs/USER_GUIDE_IT.md`._

## 1. Getting started

1. Start the app: `bash scripts/start.sh` from the repository root. It prints a local
   URL (`http://127.0.0.1:5173`) and, if your iPhone is on the same Wi-Fi, a LAN URL you
   can open on your phone (see `docs/IPHONE_ACCESS.md`).
2. On first launch, Meridian runs in **DEMO mode**: a sample portfolio with simulated
   data, clearly labeled **DEMO** everywhere it appears, so you can explore every screen
   without entering real information or a market-data API key.
3. When you're ready to use your own data, go to **Settings** and either complete the
   **onboarding wizard** (financial profile + goals) or go straight to **Portfolio** to
   create a real portfolio.

## 2. Onboarding (your financial profile)

The onboarding wizard (5 steps: basics, safety net, capital & goals, risk profile,
summary) is optional but recommended — it powers:

- The **willingness / ability / required** risk classification shown on the summary
  step, each with a plain-language explanation.
- The **position-size cap** the decision engine uses when suggesting how much to buy
  (a tighter cap if your required risk level is low).
- The **monthly contribution** used to size "buy gradually" suggestions.
- The **goal-distance projection** in Portfolio → Analysis.

Nothing here is graded — inconsistencies (e.g. "high risk tolerance but no emergency
fund") are flagged as plain-language findings, not penalties.

## 3. Building a portfolio

Go to **Portfolio → New portfolio**, then add one or more **accounts** (a label only —
Meridian never connects to a real broker). Add positions and transactions in three ways:

- **Manual position entry**: quantity, average cost, optionally a ticker or ISIN.
- **Log a transaction**: buy/sell/dividend/fee/deposit/withdrawal — this is the
  authoritative record; positions and cash balances are derived from it.
- **CSV import**: download the template, map your broker export's columns, preview a
  dry run (each row shows accepted/rejected with a reason), then commit.

A ticker (e.g. `AAPL`) is what lets Meridian look up a real price for a position. Without
one, the position is still tracked at cost, honestly labeled "not computable" for market
value rather than guessed.

## 4. Markets

**Markets** lets you search any instrument and see its latest quote, a price history
chart, and a **provenance panel**: which provider supplied it, how fresh it is
(real-time / delayed / end-of-day / cached / DEMO / simulated), and a quality score.
Every price anywhere in the app carries this same information.

## 5. Portfolio → Decisions

Click **"Analyze my portfolio"** on your portfolio's page. Meridian runs its
deterministic quant models against your current positions (only equities/ETFs with a
ticker are analyzed) and produces one decision card per position:

- **In brief**: action (Buy / Buy gradually / Hold / Reduce / Sell / Avoid adding more /
  Wait), confidence, horizon, review-by date, and an indicative amount (if your profile
  has enough data to size one).
- **Why**: one plain-language sentence — the strongest reason behind the action.
- **Full analysis**: every supporting and contrary piece of evidence, major risks, what
  would change the view, the assumptions used, and the exact confidence breakdown
  (overall / data quality / model agreement / portfolio fit).

Nothing here is a prediction. A DEMO or stale-data decision is always watermarked and
never suggests putting in new money — only conservative actions (Hold, Wait, Reduce,
Sell, Avoid) are ever produced from unverified data. You can **dismiss** a decision or
**snooze** it for 7 or 30 days; re-analyzing always creates a fresh set of decisions
(older ones are kept, not deleted, for future reference).

## 6. Portfolio → Analysis

Real, computed metrics about your whole portfolio: performance since inception (a
money-weighted return, XIRR), risk metrics (volatility, Sharpe, Sortino, Calmar, max
drawdown, historical VaR/Expected Shortfall), concentration (top-3 weight, HHI),
correlation clusters, and distance from each goal (a projection under a clearly stated,
fixed assumed return — never a forecast). Anything that can't be computed yet (e.g. not
enough positions with price history) says so plainly, with the reason.

## 7. Home

Your dashboard: total value, cash, recent activity, your top decisions by confidence,
any risk flags (e.g. a concentration warning), a freshness summary of your data, and
goal progress bars.

## 8. Learn

Every technical term used anywhere in the app — return, volatility, drawdown, Sharpe,
Sortino, RSI, MACD, ATR, VaR, Expected Shortfall, diversification, correlation,
concentration, momentum, moving average, XIRR, confidence, freshness, and more — has a
beginner-friendly entry here: what it means, why it matters, its limitation, and a
worked example. The same explanations appear as tooltips wherever the term is used
elsewhere in the app.

## 9. Settings

Language (Italian/English), base currency, theme, Low Resource Mode, DEMO mode, and
**Providers**: enter your own free Alpha Vantage API key to replace DEMO/cached data
with real quotes (get one at https://www.alphavantage.co/support/#api-key), see quota
usage, test the connection, and manage the local price cache.

## 10. Data, privacy, and honesty

- All data lives in `data/local/meridian.db` on your Mac — nothing is uploaded anywhere.
- No broker credentials are ever requested or stored.
- Every number is traceable: observed fact, calculated metric, statistical estimate,
  model output, or assumption — the UI always tells you which, and DEMO/simulated data
  is always visibly labeled.
- Confidence never goes up when the underlying data quality goes down — that's a tested
  invariant, not just a design intention.

## 11. Limitations

See `docs/LIMITATIONS.md` for the complete, explicit list of what v0.1 does not do
(no live trading, no broker automation, no LLM, no watchlists, and more) and the known
simplifications in what it does compute.
