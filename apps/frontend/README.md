# apps/frontend

Meridian frontend: React + TypeScript + Vite PWA.

**Phase 0 status:** tooling only. `App.tsx` is a placeholder — real screens (onboarding,
dashboard, decision cards, i18n, dark design system) start in Phase 1 per
`docs/ROADMAP.md`.

## Stack

- [Vite](https://vite.dev/) 6 + React 19 + TypeScript (strict mode)
- [ESLint](https://eslint.org/) 9 (flat config) + [Prettier](https://prettier.io/)
- [Vitest](https://vitest.dev/) + [React Testing Library](https://testing-library.com/react)

Vite is pinned to the 6.x line rather than latest (8.x) — see the Phase 0 entry in
`docs/IMPLEMENTATION_PLAN.md` for why (an npm optional-dependency issue with Vite 8's
Rolldown bundler on Node < 22.12).

## Scripts

Run from this directory (or via `bash scripts/setup.sh` / `bash scripts/test.sh` from the
repo root, which wrap these):

```bash
npm run dev          # start the dev server
npm run build         # type check + production build
npm run test           # run Vitest once
npm run lint            # ESLint
npm run format           # Prettier check
npm run format:write      # Prettier auto-fix
npm run typecheck          # tsc --noEmit
```
