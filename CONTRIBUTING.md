# Contributing to Meridian

This is currently a single-developer project built in phases with Claude Code. `CLAUDE.md`
is the binding constitution for how work happens in this repository — read it before making
changes.

## Workflow

- Work proceeds phase by phase, per `docs/ROADMAP.md`. Do not start a phase's work until the
  previous phase's acceptance criteria pass (`bash scripts/test.sh` green, docs updated).
- Commit in small, logical steps with clear messages. Each phase ends with a tagged checkpoint
  commit (e.g. `phase-0-complete`).
- Never rewrite published history.

## Before committing

```bash
bash scripts/setup.sh   # first time / after dependency changes
bash scripts/test.sh    # backend + frontend lint, type check, tests
```

Both must pass. If the frontend exists, also run `npm run build` inside `apps/frontend`.

## Code standards

- Python: Ruff + mypy clean, type hints on public functions, Pydantic schemas for API I/O.
- TypeScript: strict mode, ESLint + Prettier clean.
- Financial calculations require known-value tests (hand-computed fixtures) and invariant
  tests. Never fabricate results, endpoints, or test outcomes — see `CLAUDE.md` §2.
- No secrets, credentials, or personal financial data ever committed. `.gitignore` and
  `.env.example` are the source of truth for what's excluded.

## Documentation

Update relevant docs in the same change as the code they describe. `docs/IMPLEMENTATION_PLAN.md`
is the running phase log (assumptions, risks, decisions, factual phase reports).
