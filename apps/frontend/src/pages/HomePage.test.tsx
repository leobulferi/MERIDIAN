import { screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { renderWithProviders } from '../test/renderWithProviders'
import { HomePage } from './HomePage'

const HEALTH_OK = {
  status: 'ok' as const,
  app_version: '0.1.0',
  demo_mode: true,
  backend: { status: 'ok' as const, detail: null },
  database: {
    status: 'ok' as const,
    detail: null,
    current_revision: 'abc123',
    migration_head: 'abc123',
    up_to_date: true,
  },
  generated_at: '2026-01-01T00:00:00Z',
}

const EMPTY_PORTFOLIOS = { items: [], total: 0, page: 1, page_size: 20 }

const DEMO_PORTFOLIO = {
  id: 1,
  name: 'Demo Portfolio',
  base_currency: 'EUR',
  is_demo: true,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const POPULATED_DASHBOARD = {
  portfolio_id: 1,
  portfolio_name: 'Demo Portfolio',
  is_demo: true,
  base_currency: 'EUR',
  has_data: true,
  total_invested_by_currency: [{ currency: 'EUR', amount: 1000 }],
  current_value_by_currency: [{ currency: 'EUR', amount: 1000 }],
  total_unrealized_pnl_by_currency: [],
  value_basis: 'at_cost_awaiting_market_data' as const,
  positions_with_market_data: 0,
  positions_without_market_data: 1,
  total_in_base_currency: 1500,
  total_in_base_currency_note: null,
  cash_by_currency: [{ currency: 'EUR', amount: 500 }],
  allocation_by_asset_class: [],
  allocation_by_currency: [],
  goal_progress: [],
  recent_transactions: [],
  generated_at: '2026-01-01T00:00:00Z',
}

describe('HomePage', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows a loading skeleton while health is pending', () => {
    vi.spyOn(api, 'getHealth').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'listPortfolios').mockResolvedValue(EMPTY_PORTFOLIOS)

    renderWithProviders(<HomePage />)

    expect(screen.getByTestId('home-status-loading')).toBeInTheDocument()
  })

  it('shows system status once health resolves', async () => {
    vi.spyOn(api, 'getHealth').mockResolvedValue(HEALTH_OK)
    vi.spyOn(api, 'listPortfolios').mockResolvedValue(EMPTY_PORTFOLIOS)

    renderWithProviders(<HomePage />)

    await waitFor(() => expect(screen.getByText('0.1.0')).toBeInTheDocument())
    expect(screen.getAllByText('ok')).toHaveLength(2) // backend + database status
  })

  it('shows an error state with a retry action when health fails', async () => {
    vi.spyOn(api, 'getHealth').mockRejectedValue(new Error('network down'))
    vi.spyOn(api, 'listPortfolios').mockResolvedValue(EMPTY_PORTFOLIOS)

    renderWithProviders(<HomePage />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(screen.getByRole('button', { name: 'Riprova' })).toBeInTheDocument()
  })

  it('renders the welcome title in Italian by default and switches to English', async () => {
    vi.spyOn(api, 'getHealth').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'listPortfolios').mockResolvedValue(EMPTY_PORTFOLIOS)

    renderWithProviders(<HomePage />)
    expect(screen.getByText('Benvenuto in Meridian')).toBeInTheDocument()

    await i18n.changeLanguage('en')
    expect(screen.getByText('Welcome to Meridian')).toBeInTheDocument()
  })

  describe('portfolio dashboard section', () => {
    it('shows the empty state with onboarding/portfolio CTAs when there is no portfolio', async () => {
      vi.spyOn(api, 'getHealth').mockResolvedValue(HEALTH_OK)
      vi.spyOn(api, 'listPortfolios').mockResolvedValue(EMPTY_PORTFOLIOS)

      renderWithProviders(<HomePage />)

      await waitFor(() =>
        expect(screen.getByRole('link', { name: /procedura guidata/i })).toBeInTheDocument(),
      )
      expect(screen.getByRole('link', { name: /vedi i portafogli/i })).toBeInTheDocument()
    })

    it('shows the DEMO badge and populated numbers for a demo portfolio with data', async () => {
      vi.spyOn(api, 'getHealth').mockResolvedValue(HEALTH_OK)
      vi.spyOn(api, 'listPortfolios').mockResolvedValue({
        items: [DEMO_PORTFOLIO],
        total: 1,
        page: 1,
        page_size: 20,
      })
      vi.spyOn(api, 'getDashboard').mockResolvedValue(POPULATED_DASHBOARD)
      // HomeDecisionsSummary (Phase 4) fires its own queries — keep them pending so
      // this test stays isolated to the dashboard section.
      vi.spyOn(api, 'listDecisions').mockReturnValue(new Promise(() => {}))
      vi.spyOn(api, 'getPortfolioAnalysis').mockReturnValue(new Promise(() => {}))

      renderWithProviders(<HomePage />)

      await waitFor(() => expect(screen.getByText('Demo Portfolio')).toBeInTheDocument())
      expect(screen.getByText('DEMO')).toBeInTheDocument()
      // total_in_base_currency = 1500 EUR, locale-formatted
      expect(screen.getByText(/1\.500/)).toBeInTheDocument()
    })

    it('shows an empty-body message when the portfolio exists but has no data yet', async () => {
      vi.spyOn(api, 'getHealth').mockResolvedValue(HEALTH_OK)
      vi.spyOn(api, 'listPortfolios').mockResolvedValue({
        items: [{ ...DEMO_PORTFOLIO, is_demo: false }],
        total: 1,
        page: 1,
        page_size: 20,
      })
      vi.spyOn(api, 'getDashboard').mockResolvedValue({
        ...POPULATED_DASHBOARD,
        is_demo: false,
        has_data: false,
      })
      vi.spyOn(api, 'listDecisions').mockReturnValue(new Promise(() => {}))
      vi.spyOn(api, 'getPortfolioAnalysis').mockReturnValue(new Promise(() => {}))

      renderWithProviders(<HomePage />)

      await waitFor(() => expect(screen.getByText('Demo Portfolio')).toBeInTheDocument())
      expect(screen.queryByText('DEMO')).not.toBeInTheDocument()
      expect(
        screen.getByText(
          'Completa la procedura guidata e crea un portafoglio per vedere qui i tuoi numeri, oppure esplora il portafoglio DEMO.',
        ),
      ).toBeInTheDocument()
    })
  })
})
