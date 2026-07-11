/**
 * Hand-written TypeScript mirror of the backend's Pydantic API schemas
 * (`apps/backend/src/meridian_backend/domain/schemas.py`).
 *
 * No build step / npm package here by design (Phase 1): the frontend imports this file
 * directly via the `@meridian/shared` path alias (see `apps/frontend/tsconfig.app.json`
 * and `vite.config.ts`). If the API surface grows large enough to warrant generation
 * from the backend's OpenAPI schema, that can replace this file without changing the
 * import path consumers use.
 */

export type Language = 'it' | 'en'
export type Theme = 'dark'

export interface ApiErrorEnvelope {
  error: {
    code: string
    message: string
    details: unknown
  }
}

export interface ComponentStatus {
  status: 'ok' | 'error'
  detail: string | null
}

export interface DatabaseStatus {
  status: 'ok' | 'error'
  detail: string | null
  current_revision: string | null
  migration_head: string | null
  up_to_date: boolean
}

export interface HealthResponse {
  status: 'ok' | 'degraded'
  app_version: string
  demo_mode: boolean
  backend: ComponentStatus
  database: DatabaseStatus
  generated_at: string
}

export interface NetworkUrls {
  backend: string
  frontend: string
}

export interface DiagnosticsResponse extends HealthResponse {
  environment: string
  low_resource_mode: boolean
  python_version: string
  platform: string
  network: NetworkUrls
  iphone_access_hint: string
}

export interface UserSettings {
  language: Language
  base_currency: string
  theme: Theme
  low_resource_mode: boolean
  demo_mode: boolean
  updated_at: string
}

export interface UserSettingsUpdate {
  language?: Language
  base_currency?: string
  theme?: Theme
  low_resource_mode?: boolean
  demo_mode?: boolean
}

export const ALLOWED_CURRENCIES = ['EUR', 'USD', 'GBP', 'CHF'] as const
export type AllowedCurrency = (typeof ALLOWED_CURRENCIES)[number]
