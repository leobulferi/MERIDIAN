# Market Data Providers

Per `CLAUDE.md` §1/§2: every provider below was verified against its own current
documentation and, where noted, live-tested with real network calls during the Phase 3
session (2026-07-12) and the Phase 4.1 session (2026-07-15). Nothing here is asserted
from memory or training-data recall.

## Status summary

| Provider | Role | Status |
|---|---|---|
| Demo (Meridian-internal) | Always-on fallback | Built-in, deterministic, `data/demo/market/` (now includes 2 Italian equities, Phase 4.1) |
| Alpha Vantage | Primary real provider (equities/ETFs, US confirmed) | **VERIFIED for US**; Borsa Italiana (`.MI`) support is **UNVERIFIED** — see Phase 4.1 section below |
| Twelve Data | Considered for Italy coverage, rejected | Free tier explicitly excludes EU markets (see below) |
| EODHD | Considered for Italy coverage, rejected | Community-confirmed no Borsa Italiana support on any plan (see below) |
| Stooq | Considered, rejected | Not implemented (see below) |
| Frankfurter (ECB-backed FX) | FX rates, future use | Verified reachable; **not implemented** this phase (out of scope, see below) |

---

## Alpha Vantage — VERIFIED

**Documentation read this session:** `https://www.alphavantage.co/documentation/`,
`https://www.alphavantage.co/premium/`, `https://www.alphavantage.co/support/#api-key`.

- **Auth:** API key via `apikey` query parameter. Free signup requires only an email
  address, a short description of who you are, and an optional organization name — no
  credit card. Get one at <https://www.alphavantage.co/support/#api-key>.
- **Rate limit (free tier):** **25 API requests per day**, stated explicitly on the
  pricing page. No specific requests-per-minute figure is published for the free tier;
  Meridian treats the free tier as extremely scarce and throttles/dedupes aggressively
  (see `ProviderConfiguration`/quota tracker below) rather than assuming any headroom.
- **Endpoints used:**
  - `TIME_SERIES_DAILY_ADJUSTED` — daily OHLCV + adjusted close + split/dividend events.
    `https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol={SYMBOL}&apikey={KEY}`
  - `GLOBAL_QUOTE` — latest quote (price, volume, latest trading day, previous close).
    `https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={SYMBOL}&apikey={KEY}`
  - `SYMBOL_SEARCH` — instrument search by free-text query (documented, not live-tested
    this session due to the 25/day quota — implemented per docs, marked for a follow-up
    live check before Phase 3's UI is relied upon for search in daily use).
- **Freshness:** free tier has no `entitlement=realtime`/`entitlement=delayed` access
  (those require a paid plan). By default, "the quote endpoint is updated at the end of
  each trading day" — confirmed empirically (see live test below): a Sunday request
  returned `"latest trading day": "2026-07-10"` (the prior Friday), not intraday data.
  Meridian categorizes all free-tier Alpha Vantage responses as **EOD**, never REALTIME
  or DELAYED (both would be false claims on this tier).
- **Terms of Service:** the ToS document (`https://www.alphavantage.co/terms_of_service/`)
  is a PDF that this session's tooling could not extract as readable text — **not fully
  verified**. What's confirmed from the support/documentation pages: the free tier is
  explicitly offered for the stated 25-requests/day usage; no redistribution or public
  re-API is implied anywhere in the documentation pages read. Meridian's usage stays
  conservative and consistent with the product's local-first, single-user design
  (CLAUDE.md §1 "Product vision"): data is cached locally for one user's own portfolio
  valuation only, never re-served to third parties or exposed as a public endpoint. If
  you require a legally definitive answer on caching/redistribution terms, read the PDF
  ToS directly before relying on this in a context beyond personal use.

**Live test performed this session** (2026-07-12, via `curl`, using Alpha Vantage's
public documented `apikey=demo` key, which per their docs works for a small set of demo
symbols including `IBM`):

```
GET https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol=IBM&apikey=demo
→ 200 OK
{
  "Global Quote": {
    "01. symbol": "IBM", "02. open": "297.2600", "03. high": "298.7700",
    "04. low": "287.5000", "05. price": "287.5600", "06. volume": "3640089",
    "07. latest trading day": "2026-07-10", "08. previous close": "295.3000",
    "09. change": "-7.7400", "10. change percent": "-2.6211%"
  }
}

GET https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol=IBM&apikey=demo
→ 200 OK, real daily OHLCV time series returned (verified structure, multiple days)
```

Both documented endpoints returned real, correctly-shaped, current data. The adapter
(`apps/backend/src/meridian_backend/providers/alpha_vantage.py`) parses exactly this
shape. **Not** live-tested with a personal (non-`demo`) API key or for arbitrary
symbols/`SYMBOL_SEARCH`, since doing so would consume part of a real user's 25/day quota
during development — the `demo` key test above is sufficient to verify the adapter's
parsing logic against real, live responses without spending anyone's quota.

---

## Stooq — considered, rejected (not implemented)

Stooq's CSV export (`https://stooq.com/q/d/l/?s=aapl.us&i=d`) was the first candidate
tried (it's a well-known no-key CSV endpoint). Live-tested this session:

```
GET https://stooq.com/q/d/l/?s=aapl.us&i=d
→ 200 OK, but the body is an HTML/JavaScript proof-of-work bot-verification challenge
  page, not CSV data — the endpoint now requires a JS-capable client to solve a
  SHA-256 proof-of-work puzzle and pass a `/__verify` check before serving real data.
```

Meridian does not implement anything that solves an anti-bot challenge to reach data —
that would be circumventing a site's explicit bot protection, which CLAUDE.md §6
prohibits ("never scrape private/logged-in pages"; more broadly, deliberately defeating
a site's stated anti-automation measure is not "using a documented API"). Stooq is
**not used**. If Stooq later ships an official, documented API with a key, it can be
reconsidered.

## Frankfurter (ECB-backed FX rates) — verified reachable, not implemented this phase

Live-tested this session:

```
GET https://api.frankfurter.dev/v1/latest?base=EUR&symbols=USD
→ 200 OK
{"amount":1.0,"base":"EUR","date":"2026-07-10","rates":{"USD":1.143}}
```

No API key required, no documented quota beyond generic abuse throttling, free for
personal and commercial use, blended rates from 84 central banks. This is a strong
candidate for a future **FX-conversion feature** — it would directly resolve the
Phase 2-documented limitation where `DashboardResponse.total_in_base_currency` is `null`
for portfolios holding more than one currency (see Phase 2 report in
`docs/IMPLEMENTATION_PLAN.md`). It is verified working but **not implemented** in Phase 3:
this phase's scope is instrument price data (equities/ETFs) via one verified provider,
and FX conversion is a separate, cross-cutting concern better done as its own scoped
change. Documented here so it isn't re-researched from scratch later.

---

## Capability matrix (v0.1)

| Capability | DemoProvider | Alpha Vantage |
|---|---|---|
| Instrument search | ✅ (fixture universe only) | ✅ (`SYMBOL_SEARCH`, per docs) |
| Instrument metadata | ✅ | ✅ (`GLOBAL_QUOTE` symbol echo only — no dedicated metadata endpoint verified) |
| Latest quote | ✅ | ✅ (`GLOBAL_QUOTE`, EOD freshness on free tier) |
| Daily OHLCV history | ✅ (3 years, ~10 instruments) | ✅ (`TIME_SERIES_DAILY_ADJUSTED`) |
| Intraday | `NotImplemented` | `NotImplemented` |
| Fundamentals | `NotImplemented` | `NotImplemented` |
| Dividends (as own feed) | `NotImplemented` | `NotImplemented` (present as a field within OHLCV, not a separate feed) |
| News | `NotImplemented` | `NotImplemented` |
| Macro | `NotImplemented` | `NotImplemented` |

`NotImplemented` slots are declared on the `MarketDataProvider` protocol (see
`apps/backend/src/meridian_backend/providers/base.py`) so later phases can implement
them per-provider without changing the interface shape.

---

## Phase 4.1 — Borsa Italiana coverage investigation (2026-07-15)

The v0.1.1 improvement request asked for verified coverage of both US and Italian
(Borsa Italiana, `.MI`-suffixed) equities. This section documents what was actually
checked, live, before making a decision — no provider below is claimed to work beyond
what was directly observed.

### Candidates evaluated for Italy coverage

**Twelve Data** — `https://twelvedata.com/pricing` (fetched live this session). The free
"Basic" plan is documented as "Real-time US equities and ETFs" + forex + crypto, "3"
exchanges total; EU market data (which includes Borsa Italiana) is gated behind the Pro
plan ($191/month, "70+ markets", "Real-time EU market data"). **Rejected**: no free-tier
path to Italy.

**EODHD** — `https://eodhd.com/pricing` and
`https://eodhd.com/financial-apis/exchanges-api-list-of-tickers-and-trading-hours/`
(fetched live). Free tier: 20 requests/day (scarcer than Alpha Vantage's 25/day), no
credit card required. Their own exchange-list documentation shows example exchanges (US,
LSE, Warsaw) but never mentions Italy/Borsa Italiana/`.MI`. A web search turned up
`https://forum.eodhd.com/t/italy-stock-exchange/738` — a community forum thread where a
user explicitly requests Borsa Italiana (citing `ISP.MI`, `ENI.MI`, `RACE.MI`) with no
resolution reported over multiple years. **Rejected**: no credible path to Italy on any
plan, not just the free one.

**Stooq** — already rejected in the Phase 3 section above (anti-bot challenge page).
Unchanged this phase.

### Alpha Vantage: what was actually verified for Italy, and what wasn't

No personal Alpha Vantage API key was available this session (none is configured in this
repository, and creating one requires a real user's email — not something to do on the
user's behalf without asking). The `demo` key only serves a small fixed set of demo
responses (confirmed live: `SYMBOL_SEARCH` with `keywords=Ferrari` and `GLOBAL_QUOTE` with
`symbol=RACE.MI` both returned the demo-key's generic
`"The demo API key is for demo purposes only"` message, not real data) — so `.MI` symbols
could **not** be live-tested against `GLOBAL_QUOTE`/`TIME_SERIES_DAILY_ADJUSTED`, the two
endpoints Meridian actually calls for prices.

One thing *was* live-tested successfully with the demo key: `LISTING_STATUS` (Alpha
Vantage's bulk symbol directory), which is documented as covering "active or delisted
**US** stocks and ETFs" specifically (confirmed via a web search of Alpha Vantage's own
docs text) — so it was never expected to include Italy, and it didn't: the ~14,189 rows
returned covered only NASDAQ/NYSE/BATS/AMEX/NYSE ARCA/NYSE MKT. Notably, **Ferrari
(`RACE`) is in this directory as a NYSE listing** — Ferrari N.V. is dual-listed on NYSE
and Borsa Italiana, so Meridian can serve Ferrari today via its NYSE ticker (`RACE`, USD)
with full Phase 3 verification standing. **Eni does not appear** (no US listing), and
would need a working `.MI` symbol to be priced by Alpha Vantage.

Separately, Alpha Vantage's own documentation (`https://www.alphavantage.co/documentation/`,
re-read this session) shows worked examples of exchange-suffixed symbols for the UK
(`TSCO.LON`), Germany (`MBG.DEX`), Canada (`SHOP.TRT`/`GPV.TRV`), India (`RELIANCE.BSE`),
and China (`600104.SHH`/`000002.SHZ`), plus the claim "100,000+ symbols we support" — but
no Italy/Milan/Borsa Italiana example anywhere in the documentation text.

**Decision (confirmed with the user):** rather than block this feature on obtaining and
spending a real API key's quota, or downgrading Italian coverage to demo-only data,
Meridian passes `.MI`-suffixed symbols to Alpha Vantage exactly like any other symbol
(`apps/backend/src/meridian_backend/providers/alpha_vantage.py` does zero symbol
normalization either way) and lets the existing fallback chain handle whatever happens:
if Alpha Vantage accepts a `.MI` symbol, the user gets real EOD data with full
provenance; if it rejects it (`ProviderError`), the normal cache → demo fallback applies,
exactly like any other unsupported symbol — never a crash, never a silent wrong number.
**This means Borsa Italiana support via Alpha Vantage is UNVERIFIED, not confirmed
working**, and should be re-verified with a real key before being relied on. The `4.
region` field Alpha Vantage's `SYMBOL_SEARCH` documents (confirmed present in their
examples) is parsed into `InstrumentSearchResult.exchange` so that if/when Italian
results do come back, the UI shows an honest exchange label rather than inferring one
from the symbol suffix.

### What Meridian actually ships this phase

- **Ferrari** (`RACE`, NYSE, USD) — real, Phase-3-verified Alpha Vantage coverage.
- **Eni** and a second Ferrari entry (`ENI.MI`, `RACE.MI`, Borsa Italiana, EUR) — added to
  the DEMO fixture universe (`data/demo/market/instruments.json`,
  `scripts/generate_demo_market_data.py`) so the app has *something* real-provenance-honest
  to show for Italian search/autocomplete/positions credential-free — clearly labeled
  DEMO, never presented as live Milan pricing.
- Any `.MI` symbol a user's own portfolio references is still attempted against Alpha
  Vantage in production (per the decision above) before falling back to cache/demo —
  documented here as the current, honest state rather than hidden behind demo-only data.
