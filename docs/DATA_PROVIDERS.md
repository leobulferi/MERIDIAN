# Market Data Providers

Per `CLAUDE.md` §1/§2: every provider below was verified against its own current
documentation and, where noted, live-tested with real network calls during the Phase 3
session (2026-07-12). Nothing here is asserted from memory or training-data recall.

## Status summary

| Provider | Role | Status |
|---|---|---|
| Demo (Meridian-internal) | Always-on fallback | Built-in, deterministic, `data/demo/market/` |
| Alpha Vantage | Primary real provider (equities/ETFs) | **VERIFIED** — live-tested this session |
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
