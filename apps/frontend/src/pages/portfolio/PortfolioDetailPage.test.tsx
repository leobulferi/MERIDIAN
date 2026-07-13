import type { Account, Page, Portfolio, Position, Transaction } from '@meridian/shared/types'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import * as api from '../../lib/api'
import { PortfolioDetailPage } from './PortfolioDetailPage'

const PORTFOLIO: Portfolio = {
  id: 1,
  name: 'Test Portfolio',
  base_currency: 'EUR',
  is_demo: false,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const ACCOUNT: Account = {
  id: 1,
  portfolio_id: 1,
  name: 'Main',
  broker: null,
  currency: 'EUR',
  allow_negative_cash: false,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
}

const PRICED_POSITION: Position = {
  id: 1,
  account_id: 1,
  instrument: {
    id: 1,
    name: 'Apple Inc.',
    asset_class: 'equity',
    capability_status: 'full',
    currency: 'USD',
    identifiers: [{ id_type: 'ticker', value: 'AAPL' }],
    created_at: '2026-01-01T00:00:00Z',
  },
  quantity: 10,
  avg_cost: 100,
  currency: 'USD',
  opened_at: null,
  notes: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  valuation: {
    market_price: 120,
    market_value: 1200,
    unrealized_pnl: 200,
    unrealized_pnl_pct: 20,
    provenance: {
      provider: 'demo',
      source_type: 'fixture',
      symbol: 'AAPL',
      market_timestamp: '2026-07-10T00:00:00Z',
      retrieved_at: '2026-07-12T00:00:00Z',
      freshness: 'demo',
      known_delay_seconds: null,
      quality_score: 0.3,
      error: null,
    },
    not_computable_reason: null,
  },
}

const UNPRICED_POSITION: Position = {
  id: 2,
  account_id: 1,
  instrument: {
    id: 2,
    name: 'Unlisted Fund',
    asset_class: 'fund',
    capability_status: 'partial',
    currency: 'USD',
    identifiers: [],
    created_at: '2026-01-01T00:00:00Z',
  },
  quantity: 1,
  avg_cost: 500,
  currency: 'USD',
  opened_at: null,
  notes: null,
  created_at: '2026-01-01T00:00:00Z',
  updated_at: '2026-01-01T00:00:00Z',
  valuation: {
    market_price: null,
    market_value: null,
    unrealized_pnl: null,
    unrealized_pnl_pct: null,
    provenance: null,
    not_computable_reason: 'no_ticker: this instrument has no ticker symbol on file.',
  },
}

function renderAtPortfolio(id: number) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[`/portfolio/${id}`]}>
        <Routes>
          <Route path="/portfolio/:id" element={<PortfolioDetailPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('PortfolioDetailPage positions valuation', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows market value/P&L for a priced position and "not computable" for one without data', async () => {
    vi.spyOn(api, 'getPortfolio').mockResolvedValue(PORTFOLIO)
    vi.spyOn(api, 'listAccounts').mockResolvedValue([ACCOUNT])
    vi.spyOn(api, 'listPositions').mockResolvedValue({
      items: [PRICED_POSITION, UNPRICED_POSITION],
      total: 2,
      page: 1,
      page_size: 100,
    } satisfies Page<Position>)
    vi.spyOn(api, 'listTransactions').mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
    } satisfies Page<Transaction>)
    // DecisionsSection/PortfolioAnalysisSection (Phase 4) fire their own queries —
    // keep them pending so this test stays isolated to positions valuation and never
    // depends on whether a real backend happens to be reachable.
    vi.spyOn(api, 'listDecisions').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'getPortfolioAnalysis').mockReturnValue(new Promise(() => {}))

    renderAtPortfolio(1)

    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())
    expect(screen.getByText('1.200')).toBeInTheDocument() // market value, it-IT grouping
    expect(screen.getByText('+200')).toBeInTheDocument() // unrealized P&L, signDisplay
    expect(screen.getByText('DEMO — simulato, non reale')).toBeInTheDocument()

    expect(screen.getByText('Unlisted Fund')).toBeInTheDocument()
    expect(screen.getAllByText('Non calcolabile').length).toBeGreaterThan(0)
  })
})
