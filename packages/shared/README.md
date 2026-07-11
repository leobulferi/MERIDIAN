# packages/shared

Shared types and contracts used by both `apps/backend` and `apps/frontend`.

**Phase 1 status:** `src/types.ts` is a hand-written TypeScript mirror of the backend's
Pydantic API schemas (system health/diagnostics, user settings, the error envelope). It
has no build step or `package.json` — the frontend imports it directly via the
`@meridian/shared` path alias configured in `apps/frontend/tsconfig.app.json` and
`apps/frontend/vite.config.ts`. If the API surface grows large enough to warrant
generating types from the backend's OpenAPI schema instead, that can replace this file's
contents without changing the import path consumers use.
