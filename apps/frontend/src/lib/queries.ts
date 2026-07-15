import type {
  AccountCreate,
  FinancialProfileUpdate,
  GoalCreate,
  GoalUpdate,
  InstrumentCreate,
  PortfolioCreate,
  PositionCreate,
  PositionUpdate,
  ProviderConfigurationUpdate,
  TransactionCreate,
  UserSettingsUpdate,
} from '@meridian/shared/types'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'

import * as api from './api'

export const queryKeys = {
  health: ['system', 'health'] as const,
  diagnostics: ['system', 'diagnostics'] as const,
  settings: ['setup', 'settings'] as const,
  profile: ['setup', 'profile'] as const,
  goals: ['goals'] as const,
  portfolios: ['portfolios'] as const,
  portfolio: (id: number) => ['portfolios', id] as const,
  accounts: (portfolioId: number) => ['portfolios', portfolioId, 'accounts'] as const,
  dashboard: (portfolioId: number) => ['portfolios', portfolioId, 'dashboard'] as const,
  positions: (params: { accountId?: number; portfolioId?: number }) =>
    ['positions', params] as const,
  transactions: (params: { accountId?: number; portfolioId?: number }) =>
    ['transactions', params] as const,
  analysis: (portfolioId: number) => ['portfolios', portfolioId, 'analysis'] as const,
  decisions: (portfolioId: number) => ['portfolios', portfolioId, 'decisions'] as const,
  decision: (decisionId: number) => ['decisions', decisionId] as const,
  glossary: ['glossary'] as const,
}

export function useHealthQuery() {
  return useQuery({ queryKey: queryKeys.health, queryFn: api.getHealth })
}

export function useDiagnosticsQuery(enabled: boolean) {
  return useQuery({ queryKey: queryKeys.diagnostics, queryFn: api.getDiagnostics, enabled })
}

export function useSettingsQuery() {
  return useQuery({ queryKey: queryKeys.settings, queryFn: api.getSettings })
}

export function useUpdateSettingsMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: UserSettingsUpdate) => api.updateSettings(payload),
    onSuccess: (data) => {
      queryClient.setQueryData(queryKeys.settings, data)
      void queryClient.invalidateQueries({ queryKey: queryKeys.health })
    },
  })
}

// --- Profile / goals ---

export function useProfileQuery() {
  return useQuery({ queryKey: queryKeys.profile, queryFn: api.getProfile })
}

export function useUpdateProfileMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: FinancialProfileUpdate) => api.updateProfile(payload),
    onSuccess: (data) => {
      queryClient.setQueryData(queryKeys.profile, data)
    },
  })
}

export function useGoalsQuery() {
  return useQuery({ queryKey: queryKeys.goals, queryFn: api.listGoals })
}

export function useCreateGoalMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: GoalCreate) => api.createGoal(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.goals })
      void queryClient.invalidateQueries({ queryKey: queryKeys.profile })
    },
  })
}

export function useUpdateGoalMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ goalId, payload }: { goalId: number; payload: GoalUpdate }) =>
      api.updateGoal(goalId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.goals })
      void queryClient.invalidateQueries({ queryKey: queryKeys.profile })
    },
  })
}

export function useDeleteGoalMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (goalId: number) => api.deleteGoal(goalId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.goals })
      void queryClient.invalidateQueries({ queryKey: queryKeys.profile })
    },
  })
}

// --- Portfolios / accounts ---

export function usePortfoliosQuery() {
  return useQuery({ queryKey: queryKeys.portfolios, queryFn: () => api.listPortfolios() })
}

export function usePortfolioQuery(portfolioId: number) {
  return useQuery({
    queryKey: queryKeys.portfolio(portfolioId),
    queryFn: () => api.getPortfolio(portfolioId),
  })
}

export function useCreatePortfolioMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: PortfolioCreate) => api.createPortfolio(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.portfolios })
    },
  })
}

export function useDeletePortfolioMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (portfolioId: number) => api.deletePortfolio(portfolioId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.portfolios })
    },
  })
}

export function useAccountsQuery(portfolioId: number) {
  return useQuery({
    queryKey: queryKeys.accounts(portfolioId),
    queryFn: () => api.listAccounts(portfolioId),
  })
}

export function useCreateAccountMutation(portfolioId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: AccountCreate) => api.createAccount(portfolioId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.accounts(portfolioId) })
    },
  })
}

export function useDashboardQuery(portfolioId: number) {
  return useQuery({
    queryKey: queryKeys.dashboard(portfolioId),
    queryFn: () => api.getDashboard(portfolioId),
    enabled: portfolioId > 0,
  })
}

export function useResetDemoMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.resetDemo(),
    onSuccess: () => {
      void queryClient.invalidateQueries()
    },
  })
}

// --- Instruments ---

export function useSearchInstruments(query: string) {
  return useQuery({
    queryKey: ['instruments', query] as const,
    queryFn: () => api.searchInstruments(query),
    enabled: query.trim().length >= 2,
  })
}

export function useCreateInstrumentMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: InstrumentCreate) => api.createInstrument(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['instruments'] })
    },
  })
}

// --- Positions / transactions ---

export function usePositionsQuery(params: { accountId?: number; portfolioId?: number }) {
  return useQuery({
    queryKey: queryKeys.positions(params),
    queryFn: () => api.listPositions(params),
    enabled: params.accountId !== undefined || params.portfolioId !== undefined,
  })
}

export function useCreatePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: PositionCreate) => api.createPosition(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['positions'] })
      void queryClient.invalidateQueries({ queryKey: ['portfolios'] })
    },
  })
}

export function useUpdatePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ positionId, payload }: { positionId: number; payload: PositionUpdate }) =>
      api.updatePosition(positionId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['positions'] })
      void queryClient.invalidateQueries({ queryKey: ['portfolios'] })
    },
  })
}

export function useDeletePositionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (positionId: number) => api.deletePosition(positionId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['positions'] })
      void queryClient.invalidateQueries({ queryKey: ['portfolios'] })
    },
  })
}

export function useTransactionsQuery(params: { accountId?: number; portfolioId?: number }) {
  return useQuery({
    queryKey: queryKeys.transactions(params),
    queryFn: () => api.listTransactions(params),
    enabled: params.accountId !== undefined || params.portfolioId !== undefined,
  })
}

export function useCreateTransactionMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (payload: TransactionCreate) => api.createTransaction(payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['positions'] })
      void queryClient.invalidateQueries({ queryKey: ['transactions'] })
      void queryClient.invalidateQueries({ queryKey: ['portfolios'] })
    },
  })
}

// --- Market data (Phase 3) ---

export function useQuoteQuery(symbol: string, currency = 'USD') {
  return useQuery({
    queryKey: ['market-data', 'quote', symbol, currency] as const,
    queryFn: () => api.getQuote(symbol, currency),
    enabled: symbol.trim().length > 0,
    retry: false,
  })
}

export function useHistoryQuery(symbol: string, currency = 'USD', days = 90) {
  return useQuery({
    queryKey: ['market-data', 'history', symbol, currency, days] as const,
    queryFn: () => api.getHistory(symbol, currency, days),
    enabled: symbol.trim().length > 0,
    retry: false,
  })
}

export function useSearchMarketInstruments(query: string) {
  return useQuery({
    queryKey: ['market-data', 'search', query] as const,
    queryFn: () => api.searchMarketInstruments(query),
    enabled: query.trim().length >= 1,
  })
}

export function useTopGainersQuery() {
  return useQuery({
    queryKey: ['market-data', 'gainers'] as const,
    queryFn: () => api.getTopGainers(),
  })
}

// --- Providers (Phase 3) ---

export function useProvidersQuery() {
  return useQuery({ queryKey: ['providers'] as const, queryFn: api.listProviders })
}

export function useUpdateProviderConfigurationMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({
      providerName,
      payload,
    }: {
      providerName: string
      payload: ProviderConfigurationUpdate
    }) => api.updateProviderConfiguration(providerName, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['providers'] })
    },
  })
}

export function useTestProviderConnectionMutation() {
  return useMutation({
    mutationFn: (providerName: string) => api.testProviderConnection(providerName),
  })
}

export function useCacheStatsQuery() {
  return useQuery({ queryKey: ['providers', 'cache-stats'] as const, queryFn: api.getCacheStats })
}

export function useClearCacheMutation() {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.clearCache(),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['providers'] })
    },
  })
}

// --- Portfolio analysis / decisions (Phase 4) ---

export function usePortfolioAnalysisQuery(portfolioId: number) {
  return useQuery({
    queryKey: queryKeys.analysis(portfolioId),
    queryFn: () => api.getPortfolioAnalysis(portfolioId),
    enabled: portfolioId > 0,
  })
}

export function useDecisionsQuery(portfolioId: number) {
  return useQuery({
    queryKey: queryKeys.decisions(portfolioId),
    queryFn: () => api.listDecisions(portfolioId),
    enabled: portfolioId > 0,
  })
}

export function useAnalyzePortfolioMutation(portfolioId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: () => api.analyzePortfolio(portfolioId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.decisions(portfolioId) })
    },
  })
}

export function useDismissDecisionMutation(portfolioId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: (decisionId: number) => api.dismissDecision(decisionId),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.decisions(portfolioId) })
    },
  })
}

export function useSnoozeDecisionMutation(portfolioId: number) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: ({ decisionId, until }: { decisionId: number; until: string }) =>
      api.snoozeDecision(decisionId, until),
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: queryKeys.decisions(portfolioId) })
    },
  })
}

export function useGlossaryQuery() {
  return useQuery({ queryKey: queryKeys.glossary, queryFn: api.getGlossary })
}
