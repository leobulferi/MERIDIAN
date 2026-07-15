import type {
  Account,
  AccountCreate,
  AccountUpdate,
  ApiErrorEnvelope,
  CacheStats,
  ConnectionTestResult,
  CsvImportReport,
  CsvPreviewResponse,
  DashboardResponse,
  Decision,
  DiagnosticsResponse,
  FinancialProfileUpdate,
  FinancialProfileWithSummary,
  GainersResponse,
  GenerateDecisionsResponse,
  GlossaryEntry,
  Goal,
  GoalCreate,
  GoalUpdate,
  HealthResponse,
  History,
  Instrument,
  InstrumentCreate,
  InstrumentSearchResult,
  Page,
  Portfolio,
  PortfolioAnalysis,
  PortfolioCreate,
  PortfolioUpdate,
  Position,
  PositionCreate,
  PositionUpdate,
  ProviderConfigurationUpdate,
  ProviderStatus,
  Quote,
  Transaction,
  TransactionCreate,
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

async function handleErrorResponse(response: Response, path: string): Promise<never> {
  const body = (await response.json().catch(() => null)) as ApiErrorEnvelope | null
  if (body?.error) {
    throw new ApiError(body.error)
  }
  throw new Error(`Request to ${path} failed with status ${response.status}`)
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers: { 'Content-Type': 'application/json', ...init?.headers },
  })

  if (!response.ok) {
    await handleErrorResponse(response, path)
  }

  return response.json() as Promise<T>
}

async function requestVoid(path: string, init?: RequestInit): Promise<void> {
  const response = await fetch(`${API_BASE_URL}${path}`, init)
  if (!response.ok) {
    await handleErrorResponse(response, path)
  }
}

// --- System ---

export function getHealth(): Promise<HealthResponse> {
  return request<HealthResponse>('/api/v1/system/health')
}

export function getDiagnostics(): Promise<DiagnosticsResponse> {
  return request<DiagnosticsResponse>('/api/v1/system/diagnostics')
}

// --- Settings ---

export function getSettings(): Promise<UserSettings> {
  return request<UserSettings>('/api/v1/setup/settings')
}

export function updateSettings(payload: UserSettingsUpdate): Promise<UserSettings> {
  return request<UserSettings>('/api/v1/setup/settings', {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

// --- Financial profile / goals ---

export function getProfile(): Promise<FinancialProfileWithSummary> {
  return request<FinancialProfileWithSummary>('/api/v1/setup/profile')
}

export function updateProfile(
  payload: FinancialProfileUpdate,
): Promise<FinancialProfileWithSummary> {
  return request<FinancialProfileWithSummary>('/api/v1/setup/profile', {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function listGoals(): Promise<Goal[]> {
  return request<Goal[]>('/api/v1/goals')
}

export function createGoal(payload: GoalCreate): Promise<Goal> {
  return request<Goal>('/api/v1/goals', { method: 'POST', body: JSON.stringify(payload) })
}

export function updateGoal(goalId: number, payload: GoalUpdate): Promise<Goal> {
  return request<Goal>(`/api/v1/goals/${goalId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deleteGoal(goalId: number): Promise<void> {
  return requestVoid(`/api/v1/goals/${goalId}`, { method: 'DELETE' })
}

// --- Portfolios / accounts ---

export function listPortfolios(page = 1, pageSize = 20): Promise<Page<Portfolio>> {
  return request<Page<Portfolio>>(`/api/v1/portfolios?page=${page}&page_size=${pageSize}`)
}

export function getPortfolio(portfolioId: number): Promise<Portfolio> {
  return request<Portfolio>(`/api/v1/portfolios/${portfolioId}`)
}

export function createPortfolio(payload: PortfolioCreate): Promise<Portfolio> {
  return request<Portfolio>('/api/v1/portfolios', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updatePortfolio(portfolioId: number, payload: PortfolioUpdate): Promise<Portfolio> {
  return request<Portfolio>(`/api/v1/portfolios/${portfolioId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deletePortfolio(portfolioId: number): Promise<void> {
  return requestVoid(`/api/v1/portfolios/${portfolioId}`, { method: 'DELETE' })
}

export function listAccounts(portfolioId: number): Promise<Account[]> {
  return request<Account[]>(`/api/v1/portfolios/${portfolioId}/accounts`)
}

export function createAccount(portfolioId: number, payload: AccountCreate): Promise<Account> {
  return request<Account>(`/api/v1/portfolios/${portfolioId}/accounts`, {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updateAccount(accountId: number, payload: AccountUpdate): Promise<Account> {
  return request<Account>(`/api/v1/accounts/${accountId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deleteAccount(accountId: number): Promise<void> {
  return requestVoid(`/api/v1/accounts/${accountId}`, { method: 'DELETE' })
}

export function getDashboard(portfolioId: number): Promise<DashboardResponse> {
  return request<DashboardResponse>(`/api/v1/portfolios/${portfolioId}/dashboard`)
}

export function resetDemo(): Promise<Portfolio> {
  return request<Portfolio>('/api/v1/demo/reset', { method: 'POST' })
}

export function getPortfolioAnalysis(portfolioId: number): Promise<PortfolioAnalysis> {
  return request<PortfolioAnalysis>(`/api/v1/portfolios/${portfolioId}/analysis`)
}

// --- Decisions (Phase 4) ---

export function analyzePortfolio(portfolioId: number): Promise<GenerateDecisionsResponse> {
  return request<GenerateDecisionsResponse>(`/api/v1/portfolios/${portfolioId}/decisions/analyze`, {
    method: 'POST',
  })
}

export function listDecisions(portfolioId: number): Promise<Decision[]> {
  return request<Decision[]>(`/api/v1/portfolios/${portfolioId}/decisions`)
}

export function getDecision(decisionId: number): Promise<Decision> {
  return request<Decision>(`/api/v1/decisions/${decisionId}`)
}

export function dismissDecision(decisionId: number): Promise<Decision> {
  return request<Decision>(`/api/v1/decisions/${decisionId}/dismiss`, { method: 'POST' })
}

export function snoozeDecision(decisionId: number, until: string): Promise<Decision> {
  return request<Decision>(`/api/v1/decisions/${decisionId}/snooze`, {
    method: 'POST',
    body: JSON.stringify({ until }),
  })
}

// --- Glossary (Phase 4) ---

export function getGlossary(): Promise<GlossaryEntry[]> {
  return request<GlossaryEntry[]>('/api/v1/glossary')
}

// --- Instruments ---

export function searchInstruments(query: string, pageSize = 10): Promise<Page<Instrument>> {
  const q = encodeURIComponent(query)
  return request<Page<Instrument>>(`/api/v1/instruments?q=${q}&page_size=${pageSize}`)
}

export function createInstrument(payload: InstrumentCreate): Promise<Instrument> {
  return request<Instrument>('/api/v1/instruments', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// --- Positions ---

export function listPositions(params: {
  accountId?: number
  portfolioId?: number
}): Promise<Page<Position>> {
  const search = new URLSearchParams()
  if (params.accountId !== undefined) search.set('account_id', String(params.accountId))
  if (params.portfolioId !== undefined) search.set('portfolio_id', String(params.portfolioId))
  search.set('page_size', '100')
  return request<Page<Position>>(`/api/v1/positions?${search.toString()}`)
}

export function createPosition(payload: PositionCreate): Promise<Position> {
  return request<Position>('/api/v1/positions', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function updatePosition(positionId: number, payload: PositionUpdate): Promise<Position> {
  return request<Position>(`/api/v1/positions/${positionId}`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function deletePosition(positionId: number): Promise<void> {
  return requestVoid(`/api/v1/positions/${positionId}`, { method: 'DELETE' })
}

// --- Transactions ---

export function listTransactions(params: {
  accountId?: number
  portfolioId?: number
  page?: number
  pageSize?: number
}): Promise<Page<Transaction>> {
  const search = new URLSearchParams()
  if (params.accountId !== undefined) search.set('account_id', String(params.accountId))
  if (params.portfolioId !== undefined) search.set('portfolio_id', String(params.portfolioId))
  search.set('page', String(params.page ?? 1))
  search.set('page_size', String(params.pageSize ?? 20))
  return request<Page<Transaction>>(`/api/v1/transactions?${search.toString()}`)
}

export function createTransaction(payload: TransactionCreate): Promise<Transaction> {
  return request<Transaction>('/api/v1/transactions', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

// --- CSV import ---

export function csvTemplateUrl(): string {
  return `${API_BASE_URL}/api/v1/csv-import/template`
}

export function previewCsv(file: File): Promise<CsvPreviewResponse> {
  const formData = new FormData()
  formData.set('file', file)
  return fetch(`${API_BASE_URL}/api/v1/csv-import/preview`, {
    method: 'POST',
    body: formData,
  }).then(async (response) => {
    if (!response.ok) {
      await handleErrorResponse(response, '/api/v1/csv-import/preview')
    }
    return response.json() as Promise<CsvPreviewResponse>
  })
}

export function importCsv(
  accountId: number,
  file: File,
  mapping: Record<string, string>,
  dryRun: boolean,
): Promise<CsvImportReport> {
  const formData = new FormData()
  formData.set('file', file)
  formData.set('mapping', JSON.stringify(mapping))
  const path = `/api/v1/csv-import/${accountId}?dry_run=${dryRun ? 'true' : 'false'}`
  return fetch(`${API_BASE_URL}${path}`, { method: 'POST', body: formData }).then(
    async (response) => {
      if (!response.ok) {
        await handleErrorResponse(response, path)
      }
      return response.json() as Promise<CsvImportReport>
    },
  )
}

// --- Market data (Phase 3) ---

export function getQuote(symbol: string, currency = 'USD'): Promise<Quote> {
  const search = new URLSearchParams({ symbol, currency })
  return request<Quote>(`/api/v1/market-data/quote?${search.toString()}`)
}

export function getHistory(symbol: string, currency = 'USD', days = 90): Promise<History> {
  const search = new URLSearchParams({ symbol, currency, days: String(days) })
  return request<History>(`/api/v1/market-data/history?${search.toString()}`)
}

export function searchMarketInstruments(query: string): Promise<InstrumentSearchResult[]> {
  const search = new URLSearchParams({ q: query })
  return request<InstrumentSearchResult[]>(`/api/v1/market-data/search?${search.toString()}`)
}

export function getTopGainers(): Promise<GainersResponse> {
  return request<GainersResponse>('/api/v1/market-data/gainers')
}

// --- Providers (Phase 3) ---

export function listProviders(): Promise<ProviderStatus[]> {
  return request<ProviderStatus[]>('/api/v1/providers')
}

export function updateProviderConfiguration(
  providerName: string,
  payload: ProviderConfigurationUpdate,
): Promise<ProviderStatus> {
  return request<ProviderStatus>(`/api/v1/providers/${providerName}/configuration`, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}

export function testProviderConnection(providerName: string): Promise<ConnectionTestResult> {
  return request<ConnectionTestResult>(`/api/v1/providers/${providerName}/test`, {
    method: 'POST',
  })
}

export function getCacheStats(): Promise<CacheStats> {
  return request<CacheStats>('/api/v1/providers/cache/stats')
}

export function clearCache(): Promise<{ cleared: number }> {
  return request<{ cleared: number }>('/api/v1/providers/cache/clear', { method: 'POST' })
}
