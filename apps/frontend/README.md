# apps/frontend

Meridian frontend: React + TypeScript + Vite PWA.

**Phase 1 status:** installable dark-themed bilingual PWA with a working app shell
(Home + Settings functional; Portfolio/Markets/Learn are honest "coming later" screens).
No portfolio/decision UI yet — that starts in Phase 2+. See `docs/ARCHITECTURE.md` for a
current architecture snapshot and `docs/DESIGN_SYSTEM.md` for the design tokens/
components.

## Stack

- [Vite](https://vite.dev/) 6 + React 19 + TypeScript (strict mode)
- [Tailwind CSS](https://tailwindcss.com/) v4 (CSS-first `@theme` tokens, dark-only)
- [TanStack Query](https://tanstack.com/query) + [React Router](https://reactrouter.com/)
- [react-i18next](https://react.i18next.com/) (Italian default, English complete)
- [vite-plugin-pwa](https://vite-pwa-org.netlify.app/) (manifest + service worker)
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
