/**
 * Hand-written TypeScript mirror of the backend's Pydantic API schemas
 * (`apps/backend/src/meridian_backend/domain/schemas/`).
 *
 * No build step / npm package here by design (Phase 1): the frontend imports this file
 * directly via the `@meridian/shared` path alias (see `apps/frontend/tsconfig.app.json`
 * and `vite.config.ts`). If the API surface grows large enough to warrant generation
 * from the backend's OpenAPI schema, that can replace this file without changing the
 * import path consumers use. Phases 2 and 3 both kept this decision as-is (see
 * docs/IMPLEMENTATION_PLAN.md phase reports for why) — this file is now ~470 lines
 * covering the full v0.1 domain + market-data surface; revisit before Phase 4 adds the
 * decision engine's output schema.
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

export interface Page<T> {
  items: T[]
  total: number
  page: number
  page_size: number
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

// --- Financial profile / onboarding (Phase 2) ---

export type EmploymentStability = 'stable' | 'variable' | 'unstable'
export type LossTolerance = 'low' | 'medium' | 'high'
export type ExperienceLevel = 'none' | 'basic' | 'intermediate' | 'advanced'
export type DrawdownReaction = 'sell_all' | 'sell_some' | 'do_nothing' | 'buy_more'
export type ComplexityPreference = 'simple' | 'moderate' | 'advanced'
export type RiskLevel = 'low' | 'medium' | 'high'

export interface FinancialProfile {
  base_currency: string
  country: string | null
  age_range: string | null
  employment_stability: EmploymentStability | null
  net_monthly_income: number | null
  essential_monthly_expenses: number | null
  emergency_fund_amount: number | null
  has_debts: boolean
  debts_total_amount: number | null
  debts_avg_rate_pct: number | null
  initial_capital: number | null
  monthly_contribution: number | null
  liquidity_needs_months: number | null
  horizon_years: number | null
  loss_tolerance: LossTolerance | null
  experience_level: ExperienceLevel | null
  drawdown_reaction: DrawdownReaction | null
  preferred_asset_classes: string[]
  prohibited_asset_classes: string[]
  complexity_preference: ComplexityPreference | null
  dividend_need: boolean
  benchmark_preference: string | null
  completed: boolean
  updated_at: string
}

export type FinancialProfileUpdate = Partial<
  Omit<FinancialProfile, 'updated_at' | 'completed'> & { completed: boolean }
>

export interface ProfileInconsistency {
  code: string
  params: Record<string, string | number>
}

export interface ProfileSummary {
  willingness: RiskLevel | null
  ability: RiskLevel | null
  required: RiskLevel | null
  proposed_liquidity_reserve: number | null
  inconsistencies: ProfileInconsistency[]
}

export interface FinancialProfileWithSummary extends FinancialProfile {
  summary: ProfileSummary
}

export interface Goal {
  id: number
  name: string
  target_amount: number
  target_date: string | null
  notes: string | null
  created_at: string
  updated_at: string
}

export interface GoalCreate {
  name: string
  target_amount: number
  target_date?: string | null
  notes?: string | null
}

export type GoalUpdate = Partial<GoalCreate>

// --- Portfolios / accounts ---

export interface Portfolio {
  id: number
  name: string
  base_currency: string
  is_demo: boolean
  created_at: string
  updated_at: string
}

export interface PortfolioCreate {
  name: string
  base_currency?: string
}

export interface PortfolioUpdate {
  name?: string
}

export interface Account {
  id: number
  portfolio_id: number
  name: string
  broker: string | null
  currency: string
  allow_negative_cash: boolean
  created_at: string
  updated_at: string
}

export interface AccountCreate {
  name: string
  broker?: string | null
  currency?: string
  allow_negative_cash?: boolean
}

export interface AccountUpdate {
  name?: string
  broker?: string | null
  allow_negative_cash?: boolean
}

// --- Instruments ---

export type AssetClass =
  | 'equity'
  | 'etf'
  | 'bond'
  | 'fund'
  | 'crypto'
  | 'cash'
  | 'commodity'
  | 'other'
export type CapabilityStatus = 'full' | 'partial' | 'data_only' | 'unsupported'
export type IdentifierType = 'ticker' | 'isin'

export interface InstrumentIdentifier {
  id_type: IdentifierType
  value: string
}

export interface Instrument {
  id: number
  name: string
  asset_class: AssetClass
  capability_status: CapabilityStatus
  currency: string
  exchange: string | null
  identifiers: InstrumentIdentifier[]
  created_at: string
}

export interface InstrumentCreate {
  name: string
  asset_class: AssetClass
  currency?: string
  exchange?: string | null
  ticker?: string | null
  isin?: string | null
}

// --- Market data / provenance (Phase 3) ---

export type FreshnessCategory = 'realtime' | 'delayed' | 'eod' | 'cached' | 'demo' | 'simulated'
export type SourceType = 'api' | 'cache' | 'fixture'

export interface Provenance {
  provider: string
  source_type: SourceType
  symbol: string
  market_timestamp: string | null
  retrieved_at: string
  freshness: FreshnessCategory
  known_delay_seconds: number | null
  quality_score: number
  error: string | null
}

export interface Quote {
  symbol: string
  price: number
  currency: string
  previous_close: number | null
  change_pct: number | null
  provenance: Provenance
  exchange: string | null
}

export interface OhlcvBar {
  trading_date: string
  open: number
  high: number
  low: number
  close: number
  volume: number
}

export interface History {
  symbol: string
  currency: string
  bars: OhlcvBar[]
  provenance: Provenance
  downsampled: boolean
}

export interface InstrumentSearchResult {
  symbol: string
  name: string
  asset_class: string
  currency: string
  provenance: Provenance
  exchange: string | null
}

export interface Gainer {
  symbol: string
  name: string
  exchange: string | null
  currency: string
  change_pct: number
  latest_price: number
  provenance: Provenance
}

export interface GainersResponse {
  items: Gainer[]
  universe_size: number
  trading_days: number
}

export interface ProviderStatus {
  provider_name: string
  enabled: boolean
  has_api_key: boolean
  status: 'ok' | 'degraded' | 'error' | 'unknown'
  last_success_at: string | null
  last_error_at: string | null
  last_error_message: string | null
  requests_today: number
  daily_quota: number | null
  quota_reset_at: string | null
}

export interface ProviderConfigurationUpdate {
  api_key?: string | null
  enabled?: boolean
}

export interface CacheStats {
  total_points: number
  oldest_retrieved_at: string | null
  newest_retrieved_at: string | null
}

export interface ConnectionTestResult {
  ok: boolean
  message: string
}

// --- Positions ---

export interface PositionValuation {
  market_price: number | null
  market_value: number | null
  unrealized_pnl: number | null
  unrealized_pnl_pct: number | null
  provenance: Provenance | null
  not_computable_reason: string | null
}

export interface Position {
  id: number
  account_id: number
  instrument: Instrument
  quantity: number
  avg_cost: number
  currency: string
  opened_at: string | null
  notes: string | null
  created_at: string
  updated_at: string
  valuation: PositionValuation
}

export interface PositionCreate {
  account_id: number
  instrument_id?: number | null
  instrument_name?: string
  asset_class?: AssetClass
  exchange?: string | null
  ticker?: string
  isin?: string
  // Value-based entry (Phase 4.1): the current total value of the holding, in `currency`.
  // Quantity is derived from this ÷ the latest verified price; `quantity` below is only a
  // manual fallback, required when no live price is available for the instrument.
  current_value: number
  // Total amount originally paid for the WHOLE position, in `currency` — NOT a per-share
  // price (Phase 4.2: replaces the old per-share `avg_price`, which silently corrupted P&L
  // when users entered a total-sounding number). If omitted, current_value doubles as the
  // cost basis, so P&L tracks from the entry date onward.
  total_cost?: number | null
  quantity?: number | null
  currency?: string
  purchase_date?: string
  notes?: string
}

export interface PositionUpdate {
  // Same value-based / manual-quantity rules as PositionCreate apply; all fields optional,
  // only supplied fields change. account_id/instrument_id reassign the position.
  account_id?: number
  instrument_id?: number
  current_value?: number
  total_cost?: number | null
  quantity?: number
  currency?: string
  purchase_date?: string | null
  notes?: string | null
}

// --- Transactions ---

export type TransactionType = 'buy' | 'sell' | 'dividend' | 'fee' | 'deposit' | 'withdrawal'

export interface Transaction {
  id: number
  account_id: number
  instrument_id: number | null
  instrument_name: string | null
  type: TransactionType
  quantity: number | null
  price: number | null
  fees: number
  currency: string
  amount: number
  transacted_at: string
  broker: string | null
  notes: string | null
  created_at: string
}

export interface TransactionCreate {
  account_id: number
  instrument_id?: number | null
  type: TransactionType
  quantity?: number | null
  price?: number | null
  fees?: number
  currency?: string
  amount?: number | null
  transacted_at: string
  broker?: string | null
  notes?: string | null
}

// --- CSV import ---

export const CSV_TARGET_FIELDS = [
  'type',
  'instrument_name',
  'ticker',
  'isin',
  'asset_class',
  'quantity',
  'price',
  'fees',
  'currency',
  'amount',
  'transacted_at',
  'broker',
  'notes',
] as const
export type CsvTargetField = (typeof CSV_TARGET_FIELDS)[number]

export interface CsvPreviewResponse {
  headers: string[]
  sample_rows: Record<string, string>[]
  suggested_mapping: Record<string, string>
  row_count: number
}

export interface CsvRowResult {
  row_number: number
  accepted: boolean
  reason_code: string | null
  reason_message: string | null
  raw_row: Record<string, string>
}

export interface CsvImportReport {
  dry_run: boolean
  total_rows: number
  accepted_count: number
  rejected_count: number
  rows: CsvRowResult[]
}

// --- Dashboard ---

export interface CurrencyAmount {
  currency: string
  amount: number
}

export interface AllocationSlice {
  label: string
  value: number
  currency: string
  pct: number
}

export interface GoalProgress {
  goal_id: number
  name: string
  target_amount: number
  target_date: string | null
  current_amount: number
  pct: number
}

export interface DashboardResponse {
  portfolio_id: number
  portfolio_name: string
  is_demo: boolean
  base_currency: string
  has_data: boolean
  total_invested_by_currency: CurrencyAmount[]
  current_value_by_currency: CurrencyAmount[]
  total_unrealized_pnl_by_currency: CurrencyAmount[]
  value_basis: 'market_price' | 'partial_market_price' | 'at_cost_awaiting_market_data'
  positions_with_market_data: number
  positions_without_market_data: number
  total_in_base_currency: number | null
  total_in_base_currency_note: string | null
  cash_by_currency: CurrencyAmount[]
  allocation_by_asset_class: AllocationSlice[]
  allocation_by_currency: AllocationSlice[]
  goal_progress: GoalProgress[]
  recent_transactions: Transaction[]
  generated_at: string
}

// --- Portfolio analysis (Phase 4) ---

export interface PerformanceSinceInception {
  method: string
  annualized_return_pct: number | null
  not_computable_reason: string | null
}

export interface RiskMetrics {
  window_days: number
  positions_covered: number
  positions_excluded: number
  volatility_pct: number | null
  sharpe: number | null
  sortino: number | null
  calmar: number | null
  max_drawdown_pct: number | null
  historical_var_95_pct: number | null
  expected_shortfall_95_pct: number | null
  not_computable_reason: string | null
}

export interface ConcentrationMetrics {
  top_n: number
  top_n_weight_pct: number | null
  hhi: number | null
  not_computable_reason: string | null
}

export interface CorrelationCluster {
  members: string[]
}

export interface GoalDistance {
  goal_id: number
  name: string
  target_amount: number
  target_date: string | null
  projected_value: number | null
  assumed_annual_return_pct: number
  status: 'on_track' | 'behind' | 'ahead' | null
  gap_amount: number | null
  not_computable_reason: string | null
}

export interface PositionDiagnostic {
  position_id: number
  instrument_name: string
  weight_pct: number | null
  volatility_pct: number | null
  not_computable_reason: string | null
}

export interface NotComputableItem {
  metric: string
  reason: string
}

export interface PortfolioAnalysis {
  portfolio_id: number
  generated_at: string
  data_quality_score: number | null
  data_quality_label: 'good' | 'degraded' | 'poor' | 'unknown'
  performance_since_inception: PerformanceSinceInception
  allocation_by_asset_class: AllocationSlice[]
  concentration: ConcentrationMetrics
  correlation_clusters: CorrelationCluster[]
  risk: RiskMetrics
  goal_distance: GoalDistance[]
  positions: PositionDiagnostic[]
  not_computable: NotComputableItem[]
}

// --- Decisions (Phase 4) ---

export type DecisionAction =
  | 'buy'
  | 'buy_gradually'
  | 'hold'
  | 'reduce'
  | 'sell'
  | 'avoid'
  | 'wait'

export interface EvidenceItem {
  code: string
  params: Record<string, number | string>
}

export interface DecisionConfidence {
  overall: number
  data_quality: number
  model_agreement: number
  portfolio_fit: number
}

export interface Decision {
  id: number
  portfolio_id: number
  position_id: number
  instrument_id: number
  instrument_name: string
  action: DecisionAction
  current_weight_pct: number | null
  target_weight_pct: number | null
  indicative_amount: number | null
  indicative_amount_currency: string | null
  indicative_amount_not_computable_reason: string | null
  entry_price_low: number | null
  entry_price_high: number | null
  horizon: string
  review_date: string
  confidence: DecisionConfidence
  combined_score: number
  freshness: FreshnessCategory
  is_demo: boolean
  model_version: string
  supporting_evidence: EvidenceItem[]
  contrary_evidence: EvidenceItem[]
  major_risks: EvidenceItem[]
  invalidation_conditions: EvidenceItem[]
  assumptions: EvidenceItem[]
  dismissed: boolean
  snoozed_until: string | null
  created_at: string
}

export interface UnsupportedInstrument {
  instrument_id: number
  instrument_name: string
  reason: string
}

export interface GenerateDecisionsResponse {
  decisions: Decision[]
  unsupported: UnsupportedInstrument[]
  generated_at: string
}

// --- Glossary (Phase 4) ---

export interface GlossaryEntry {
  term_id: string
  category: 'returns' | 'risk' | 'indicators' | 'portfolio' | 'decisions'
  formula: string | null
}
