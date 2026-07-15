import type {
  Account,
  InstrumentSearchResult,
  Page,
  Portfolio,
  Position,
  Transaction,
} from '@meridian/shared/types'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import { ApiError } from '../../lib/api'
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
    exchange: 'NASDAQ',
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
    exchange: null,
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

const RACE_SEARCH_RESULT: InstrumentSearchResult = {
  symbol: 'RACE.MI',
  name: 'Ferrari N.V.',
  asset_class: 'equity',
  currency: 'EUR',
  exchange: 'Borsa Italiana',
  provenance: {
    provider: 'demo',
    source_type: 'fixture',
    symbol: 'RACE.MI',
    market_timestamp: null,
    retrieved_at: '2026-07-15T08:00:00Z',
    freshness: 'demo',
    known_delay_seconds: null,
    quality_score: 0.3,
    error: null,
  },
}

function mockEmptyPortfolioShell() {
  vi.spyOn(api, 'getPortfolio').mockResolvedValue(PORTFOLIO)
  vi.spyOn(api, 'listAccounts').mockResolvedValue([ACCOUNT])
  vi.spyOn(api, 'listPositions').mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 100,
  } satisfies Page<Position>)
  vi.spyOn(api, 'listTransactions').mockResolvedValue({
    items: [],
    total: 0,
    page: 1,
    page_size: 20,
  } satisfies Page<Transaction>)
  vi.spyOn(api, 'listDecisions').mockReturnValue(new Promise(() => {}))
  vi.spyOn(api, 'getPortfolioAnalysis').mockReturnValue(new Promise(() => {}))
}

describe('PortfolioDetailPage add-position form (value-based entry, Phase 4.1)', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('selects an instrument via autocomplete and submits current_value with no quantity/total_cost when both are left blank', async () => {
    mockEmptyPortfolioShell()
    vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue([RACE_SEARCH_RESULT])
    const createSpy = vi.spyOn(api, 'createPosition').mockResolvedValue({
      id: 1,
      account_id: 1,
      instrument: {
        id: 1,
        name: 'Ferrari N.V.',
        asset_class: 'equity',
        capability_status: 'full',
        currency: 'EUR',
        exchange: 'Borsa Italiana',
        identifiers: [{ id_type: 'ticker', value: 'RACE.MI' }],
        created_at: '2026-01-01T00:00:00Z',
      },
      quantity: 1.25,
      avg_cost: 400,
      currency: 'EUR',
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
        not_computable_reason: null,
      },
    })

    renderAtPortfolio(1)

    await waitFor(() =>
      expect(screen.getByText('Aggiungi posizione manualmente')).toBeInTheDocument(),
    )

    fireEvent.change(screen.getByPlaceholderText('es. Ferrari, ENI, Apple…'), {
      target: { value: 'ferrari' },
    })
    fireEvent.click(await screen.findByText('RACE.MI'))
    expect(screen.getByText('Ferrari N.V.')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Valore attuale'), { target: { value: '500' } })
    fireEvent.click(screen.getAllByRole('button', { name: 'Aggiungi' })[1]!)

    await waitFor(() =>
      expect(createSpy).toHaveBeenCalledWith(
        expect.objectContaining({
          instrument_name: 'Ferrari N.V.',
          ticker: 'RACE.MI',
          exchange: 'Borsa Italiana',
          current_value: 500,
          total_cost: undefined,
          quantity: undefined,
          currency: 'EUR',
        }),
      ),
    )
  })

  it('includes total_cost when the optional field is filled in', async () => {
    mockEmptyPortfolioShell()
    vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue([RACE_SEARCH_RESULT])
    const createSpy = vi.spyOn(api, 'createPosition').mockResolvedValue({
      id: 1,
      account_id: 1,
      instrument: {
        id: 1,
        name: 'Ferrari N.V.',
        asset_class: 'equity',
        capability_status: 'full',
        currency: 'EUR',
        exchange: 'Borsa Italiana',
        identifiers: [{ id_type: 'ticker', value: 'RACE.MI' }],
        created_at: '2026-01-01T00:00:00Z',
      },
      quantity: 1.25,
      avg_cost: 380,
      currency: 'EUR',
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
        not_computable_reason: null,
      },
    })

    renderAtPortfolio(1)
    await waitFor(() =>
      expect(screen.getByText('Aggiungi posizione manualmente')).toBeInTheDocument(),
    )

    fireEvent.change(screen.getByPlaceholderText('es. Ferrari, ENI, Apple…'), {
      target: { value: 'ferrari' },
    })
    fireEvent.click(await screen.findByText('RACE.MI'))
    fireEvent.change(screen.getByLabelText('Valore attuale'), { target: { value: '500' } })
    fireEvent.change(screen.getByLabelText('Costo totale di acquisto (facoltativo)'), {
      target: { value: '380' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: 'Aggiungi' })[1]!)

    await waitFor(() =>
      expect(createSpy).toHaveBeenCalledWith(expect.objectContaining({ total_cost: 380 })),
    )
  })

  it('reveals a manual-quantity field when the backend reports no live price is available', async () => {
    mockEmptyPortfolioShell()
    vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue([RACE_SEARCH_RESULT])
    const createSpy = vi
      .spyOn(api, 'createPosition')
      .mockRejectedValueOnce(
        new ApiError({
          code: 'no_live_price_manual_quantity_required',
          message: 'No live price is available.',
          details: null,
        }),
      )
      .mockResolvedValueOnce({
        id: 1,
        account_id: 1,
        instrument: {
          id: 1,
          name: 'Ferrari N.V.',
          asset_class: 'equity',
          capability_status: 'full',
          currency: 'EUR',
          exchange: 'Borsa Italiana',
          identifiers: [{ id_type: 'ticker', value: 'RACE.MI' }],
          created_at: '2026-01-01T00:00:00Z',
        },
        quantity: 2,
        avg_cost: 250,
        currency: 'EUR',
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
          not_computable_reason: null,
        },
      })

    renderAtPortfolio(1)
    await waitFor(() =>
      expect(screen.getByText('Aggiungi posizione manualmente')).toBeInTheDocument(),
    )

    fireEvent.change(screen.getByPlaceholderText('es. Ferrari, ENI, Apple…'), {
      target: { value: 'ferrari' },
    })
    fireEvent.click(await screen.findByText('RACE.MI'))
    fireEvent.change(screen.getByLabelText('Valore attuale'), { target: { value: '500' } })
    fireEvent.click(screen.getAllByRole('button', { name: 'Aggiungi' })[1]!)

    await waitFor(() =>
      expect(
        screen.getByText(
          'Nessun prezzo disponibile in questo momento per calcolare automaticamente la quantità. Inserisci la quantità manualmente qui sotto e riprova.',
        ),
      ).toBeInTheDocument(),
    )
    expect(screen.getByLabelText('Quantità (inserimento manuale)')).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('Quantità (inserimento manuale)'), {
      target: { value: '2' },
    })
    fireEvent.click(screen.getAllByRole('button', { name: 'Aggiungi' })[1]!)

    await waitFor(() => expect(createSpy).toHaveBeenCalledTimes(2))
    expect(createSpy).toHaveBeenLastCalledWith(expect.objectContaining({ quantity: 2 }))
  })
})

describe('PortfolioDetailPage edit/delete position (Phase 4.2)', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  function mockShellWithPricedPosition() {
    vi.spyOn(api, 'getPortfolio').mockResolvedValue(PORTFOLIO)
    vi.spyOn(api, 'listAccounts').mockResolvedValue([ACCOUNT])
    vi.spyOn(api, 'listPositions').mockResolvedValue({
      items: [PRICED_POSITION],
      total: 1,
      page: 1,
      page_size: 100,
    } satisfies Page<Position>)
    vi.spyOn(api, 'listTransactions').mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 20,
    } satisfies Page<Transaction>)
    vi.spyOn(api, 'listDecisions').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'getPortfolioAnalysis').mockReturnValue(new Promise(() => {}))
  }

  it('opens the edit panel pre-filled from the position and submits an update', async () => {
    mockShellWithPricedPosition()
    const updateSpy = vi.spyOn(api, 'updatePosition').mockResolvedValue(PRICED_POSITION)

    renderAtPortfolio(1)
    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: 'Modifica posizione' }))

    expect(screen.getByText('Modifica posizione: Apple Inc.')).toBeInTheDocument()
    // Pre-filled: current value from market_value (1200), total cost implied from
    // quantity * avg_cost (10 * 100 = 1000).
    const currentValueInputs = screen.getAllByLabelText('Valore attuale')
    expect((currentValueInputs[currentValueInputs.length - 1] as HTMLInputElement).value).toBe(
      '1200',
    )
    const totalCostInputs = screen.getAllByLabelText('Costo totale di acquisto (facoltativo)')
    expect((totalCostInputs[totalCostInputs.length - 1] as HTMLInputElement).value).toBe('1000')

    fireEvent.change(currentValueInputs[currentValueInputs.length - 1]!, {
      target: { value: '1300' },
    })
    fireEvent.click(screen.getByRole('button', { name: 'Salva' }))

    await waitFor(() =>
      expect(updateSpy).toHaveBeenCalledWith(
        1,
        expect.objectContaining({
          account_id: 1,
          current_value: 1300,
          total_cost: 1000,
          currency: 'USD',
        }),
      ),
    )
  })

  it('asks for confirmation and deletes the position', async () => {
    mockShellWithPricedPosition()
    const deleteSpy = vi.spyOn(api, 'deletePosition').mockResolvedValue(undefined)
    const confirmSpy = vi.spyOn(window, 'confirm').mockReturnValue(true)

    renderAtPortfolio(1)
    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: 'Elimina posizione' }))

    expect(confirmSpy).toHaveBeenCalled()
    await waitFor(() => expect(deleteSpy).toHaveBeenCalledWith(1))
  })

  it('does not delete when the confirmation is declined', async () => {
    mockShellWithPricedPosition()
    const deleteSpy = vi.spyOn(api, 'deletePosition').mockResolvedValue(undefined)
    vi.spyOn(window, 'confirm').mockReturnValue(false)

    renderAtPortfolio(1)
    await waitFor(() => expect(screen.getByText('Apple Inc.')).toBeInTheDocument())

    fireEvent.click(screen.getByRole('button', { name: 'Elimina posizione' }))

    expect(deleteSpy).not.toHaveBeenCalled()
  })
})
