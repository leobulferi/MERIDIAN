# PHASE 2 — Core Domain: Onboarding, Profile, Portfolios, Transactions, CSV Import, Dashboard

Read `CLAUDE.md`. Gate: `bash scripts/test.sh` passes and tag `phase-1-complete` exists. Otherwise repair first.

## Objective

The user can complete a financial onboarding wizard, create portfolios, enter positions and transactions manually or via CSV, and see a truthful dashboard — all bilingual, all validated, with demo seed data available.

## Scope

### Domain model (Alembic migration)

1. New tables: `FinancialProfile`, `Goal`, `Portfolio`, `Account`, `Instrument`, `InstrumentIdentifier` (ticker/ISIN), `Position`, `Transaction`, `CashBalance`. Include timestamps, and a `broker` metadata field on Account (free text; "Scalable Capital" is just metadata — never credentials, never scraping).
2. Instruments carry `asset_class` and a capability status enum (`FULL / PARTIAL / DATA_ONLY / UNSUPPORTED`). v0.1: equities and ETFs = FULL-track; everything else stored but marked appropriately and analyzed only where valid.
3. Derived quantities (cost basis, unrealized P&L placeholders pending market data) computed in domain services, not in routes or React.

### Onboarding (deterministic wizard only — AI mode is a later milestone)

4. Multi-step localized wizard producing a validated `FinancialProfile`: base currency, country, age range, employment/income stability, net income, essential expenses, emergency fund, debts + rates, initial capital, monthly contribution, liquidity needs, goals (target amount/date), horizon, loss tolerance, risk capacity, experience, drawdown reaction, preferred/prohibited asset classes, complexity preference, dividend need, benchmark preference. Skippable fields where sensible; everything editable later in Settings.
5. Profile summary output distinguishing **willingness vs ability vs required risk**, listing detected inconsistencies (e.g., no emergency fund + high risk) and a proposed liquidity reserve — computed by simple transparent deterministic rules, each with a beginner explanation (IT/EN).

### Portfolio management

6. CRUD for portfolios (multiple named portfolios; a committed **DEMO portfolio** seeded from `data/demo/` fixtures, always labeled DEMO and resettable via `scripts/reset_demo.sh` — create this script).
7. Manual position entry: name, ticker, ISIN, asset class, quantity, average price, purchase date, currency, fees, broker, account, notes — validated.
8. Transaction entry (BUY/SELL/DIVIDEND/FEE/DEPOSIT/WITHDRAWAL) updating positions and cash with consistency checks (sell ≤ holdings; cash cannot go negative unless explicitly permitted in settings). Invariants tested.
9. CSV import: downloadable template + generic column-mapping wizard (upload → preview → map columns → validate rows → import report of accepted/rejected rows with reasons). Safe upload handling per CLAUDE.md §6. Design the importer behind an interface so broker-specific adapters (e.g., a future verified Scalable format) can be added later.

### Dashboard (Home v1)

10. Real values from entered data: total invested, current value (= cost basis until Phase 3 supplies prices — label this honestly, e.g., "at cost, awaiting market data"), cash, allocation by asset class and currency (chart), goal progress, recent transactions, DEMO labeling, empty states inviting onboarding/first portfolio.

### API

11. `/api/v1/portfolios`, `/positions`, `/transactions`, `/goals`, `/setup/profile` — typed, paginated where lists can grow, standardized errors, OpenAPI accurate. AuditEvents for create/update/delete.

## Out of scope

Market data, prices, quant metrics, decisions, recommended portfolios, watchlists.

## Tests

- Domain: cost basis math (known-value fixtures incl. multiple buys, partial sells, fees); transaction invariants (over-sell rejected, negative cash rejected); profile validation and inconsistency rules.
- CSV: good file imports; malformed rows rejected with reasons; oversized/wrong-MIME upload rejected; path traversal blocked.
- API: CRUD + validation errors; audit events created.
- Frontend: wizard step logic + validation; import mapping flow (mocked API); dashboard renders empty, demo, and populated states.

## Acceptance criteria

- [ ] Fresh user path works end-to-end by hand: onboarding → create portfolio → add positions/transactions → dashboard shows correct numbers (verify one portfolio by hand-calculation in the phase report).
- [ ] CSV round trip: export template → fill → import → correct positions.
- [ ] Demo portfolio seeds, is labeled DEMO everywhere, and resets via script.
- [ ] All new UI complete in IT and EN, usable at iPhone width.
- [ ] `scripts/test.sh` passes; build succeeds; migrations up from empty and from phase-1 DB; `git status` clean.

## Checkpoint

Tag `phase-2-complete`. Append factual Phase 2 report to `docs/IMPLEMENTATION_PLAN.md`. Stop. Do not begin Phase 3.
