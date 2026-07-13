import type { PortfolioAnalysis } from '@meridian/shared/types'
import { screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import * as api from '../../lib/api'
import { renderWithProviders } from '../../test/renderWithProviders'
import { PortfolioAnalysisSection } from './PortfolioAnalysisSection'

const NOT_COMPUTABLE_ANALYSIS: PortfolioAnalysis = {
  portfolio_id: 1,
  generated_at: '2026-07-13T09:00:00Z',
  data_quality_score: null,
  data_quality_label: 'unknown',
  performance_since_inception: {
    method: 'money_weighted_xirr',
    annualized_return_pct: null,
    not_computable_reason: 'no_accounts',
  },
  allocation_by_asset_class: [],
  concentration: {
    top_n: 3,
    top_n_weight_pct: null,
    hhi: null,
    not_computable_reason: 'no_positions_with_computable_value',
  },
  correlation_clusters: [],
  risk: {
    window_days: 0,
    positions_covered: 0,
    positions_excluded: 0,
    volatility_pct: null,
    sharpe: null,
    sortino: null,
    calmar: null,
    max_drawdown_pct: null,
    historical_var_95_pct: null,
    expected_shortfall_95_pct: null,
    not_computable_reason: 'insufficient_positions_with_history',
  },
  goal_distance: [],
  positions: [],
  not_computable: [
    { metric: 'concentration', reason: 'no_positions_with_computable_value' },
    { metric: 'risk_metrics', reason: 'insufficient_positions_with_history' },
  ],
}

const COMPUTED_ANALYSIS: PortfolioAnalysis = {
  ...NOT_COMPUTABLE_ANALYSIS,
  data_quality_score: 0.9,
  data_quality_label: 'good',
  performance_since_inception: {
    method: 'money_weighted_xirr',
    annualized_return_pct: 12.34,
    not_computable_reason: null,
  },
  concentration: { top_n: 3, top_n_weight_pct: 55.5, hhi: 0.42, not_computable_reason: null },
  risk: {
    window_days: 250,
    positions_covered: 2,
    positions_excluded: 0,
    volatility_pct: 22.1,
    sharpe: 0.8,
    sortino: 1.1,
    calmar: 0.5,
    max_drawdown_pct: -18.2,
    historical_var_95_pct: -3.1,
    expected_shortfall_95_pct: -5.4,
    not_computable_reason: null,
  },
  not_computable: [],
}

describe('PortfolioAnalysisSection', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows honest not-computable messages when nothing can be computed yet', async () => {
    vi.spyOn(api, 'getPortfolioAnalysis').mockResolvedValue(NOT_COMPUTABLE_ANALYSIS)

    renderWithProviders(<PortfolioAnalysisSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Analisi del portafoglio')).toBeInTheDocument())
    expect(screen.getByText('Nessun conto ancora presente.')).toBeInTheDocument()
    expect(
      screen.getByText(
        'Le metriche di rischio richiedono almeno 2 posizioni con storico prezzi utilizzabile.',
      ),
    ).toBeInTheDocument()
    expect(
      screen.getByText('Nessuna posizione con un valore calcolabile ancora.'),
    ).toBeInTheDocument()
  })

  it('renders real computed metrics with the data-quality badge', async () => {
    vi.spyOn(api, 'getPortfolioAnalysis').mockResolvedValue(COMPUTED_ANALYSIS)

    renderWithProviders(<PortfolioAnalysisSection portfolioId={1} />)

    await waitFor(() =>
      expect(
        screen.getByText('Buona — basata su dati aggiornati e di alta qualità'),
      ).toBeInTheDocument(),
    )
    expect(screen.getByText(/12,34%/)).toBeInTheDocument() // annualized return, it-IT decimal comma
    expect(screen.getByText('-18,2%')).toBeInTheDocument() // max drawdown (its own <dd>)
  })
})
