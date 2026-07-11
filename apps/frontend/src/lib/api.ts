import type {
  ApiErrorEnvelope,
  DiagnosticsResponse,
  HealthResponse,
  UserSettings,
  UserSettingsUpdate,
} from '@meridian/shared/types'

// Same host the frontend was loaded from (localhost, 127.0.0.1, or a LAN IP when
// accessed from an iPhone — see docs/IPHONE_ACCESS.md), backend's fixed dev port.
const API_BASE_URL: string =
  import.meta.env.VITE_API_BASE_URL ?? `http://${window.location.hostname}:8000`

export class ApiError extends Error {
  code: string
  details: unknown

  constructor(envelope: ApiErrorEnvelope['error']) {
    super(envelope.message)
    this.name = 'ApiError'
    this.code = envelope.code
    this.details = envelope.details
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as ApiErrorEnvelope | null
    if (body?.error) {
      throw new ApiError(body.error)
    }
    throw new Error(`Request to ${path} failed with status ${response.status}`)
  }

  return response.json() as Promise<T>
}

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/api/v1/system/health')
}

export function getDiagnostics(): Promise<DiagnosticsResponse> {
  return request<DiagnosticsResponse>('/api/v1/system/diagnostics')
}

export function getSettings(): Promise<UserSettings> {
  return request<UserSettings>('/api/v1/setup/settings')
}

export function updateSettings(payload: UserSettingsUpdate): Promise<UserSettings> {
  return request<UserSettings>('/api/v1/setup/settings', {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}
