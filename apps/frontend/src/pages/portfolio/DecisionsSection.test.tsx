import type { Decision } from '@meridian/shared/types'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import * as api from '../../lib/api'
import { renderWithProviders } from '../../test/renderWithProviders'
import { DecisionsSection } from './DecisionsSection'

const BASE_DECISION: Decision = {
  id: 1,
  portfolio_id: 1,
  position_id: 1,
  instrument_id: 1,
  instrument_name: 'Apple Inc.',
  action: 'hold',
  current_weight_pct: 100,
  target_weight_pct: 100,
  indicative_amount: null,
  indicative_amount_currency: null,
  indicative_amount_not_computable_reason: 'not_applicable_for_this_action',
  entry_price_low: 228,
  entry_price_high: 236,
  horizon: 'six_to_twelve_months',
  review_date: '2026-10-01',
  confidence: { overall: 0.3, data_quality: 0.3, model_agreement: 1, portfolio_fit: 1 },
  combined_score: 0.05,
  freshness: 'demo',
  is_demo: true,
  model_version: 'ensemble-v1',
  supporting_evidence: [
    { code: 'trend_mixed_signals', params: { price: 234.3, sma_short: 229.6, sma_long: 244.2 } },
  ],
  contrary_evidence: [],
  major_risks: [{ code: 'trend_unclear', params: {} }],
  invalidation_conditions: [{ code: 'invalidation_price_closes_below_sma_long', params: {} }],
  assumptions: [{ code: 'assumption_sizing_fixed_percentage_rule', params: {} }],
  dismissed: false,
  snoozed_until: null,
  created_at: '2026-07-13T09:00:00Z',
}

describe('DecisionsSection', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows the empty state when there are no decisions yet', async () => {
    vi.spyOn(api, 'listDecisions').mockResolvedValue([])

    renderWithProviders(<DecisionsSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Nessuna decisione ancora')).toBeInTheDocument())
  })

  it('renders a decision card with action badge, confidence, and the DEMO watermark', async () => {
    vi.spyOn(api, 'listDecisions').mockResolvedValue([BASE_DECISION])

    renderWithProviders(<DecisionsSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())
    expect(screen.getByText('Mantieni')).toBeInTheDocument()
    expect(
      screen.getByText('DEMO — basato su dati simulati, non è una raccomandazione reale'),
    ).toBeInTheDocument()
  })

  it('expands to show the full analysis with supporting evidence and invalidation conditions', async () => {
    vi.spyOn(api, 'listDecisions').mockResolvedValue([BASE_DECISION])

    renderWithProviders(<DecisionsSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: 'Mostra analisi completa' }))

    expect(screen.getByText('Elementi a favore')).toBeInTheDocument()
    expect(
      screen.getByText(
        'Prezzo (234.3), media a breve (229.6) e media a lungo (244.2) non concordano su un trend chiaro.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText('Questa view cambierebbe se…')).toBeInTheDocument()
  })

  it('calls analyzePortfolio when "Analizza il mio portafoglio" is clicked', async () => {
    vi.spyOn(api, 'listDecisions').mockResolvedValue([])
    const analyzeSpy = vi.spyOn(api, 'analyzePortfolio').mockResolvedValue({
      decisions: [BASE_DECISION],
      unsupported: [],
      generated_at: '2026-07-13T09:00:00Z',
    })

    renderWithProviders(<DecisionsSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Nessuna decisione ancora')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: 'Analizza il mio portafoglio' }))

    await waitFor(() => expect(analyzeSpy).toHaveBeenCalledWith(1))
  })

  it('dismisses a decision after confirmation', async () => {
    vi.spyOn(api, 'listDecisions').mockResolvedValue([BASE_DECISION])
    const dismissSpy = vi
      .spyOn(api, 'dismissDecision')
      .mockResolvedValue({ ...BASE_DECISION, dismissed: true })
    vi.spyOn(window, 'confirm').mockReturnValue(true)

    renderWithProviders(<DecisionsSection portfolioId={1} />)

    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())
    fireEvent.click(screen.getByRole('button', { name: 'Ignora' }))

    await waitFor(() => expect(dismissSpy).toHaveBeenCalledWith(1))
  })
})
