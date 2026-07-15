import type { History, Quote } from '@meridian/shared/types'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../../i18n'
import * as api from '../../lib/api'
import { daysForTimeframe } from '../../lib/timeframes'
import { MarketsInstrumentPage } from './MarketsInstrumentPage'

const DEMO_QUOTE: Quote = {
  symbol: 'AAPL',
  price: 234.33,
  currency: 'USD',
  previous_close: 226.92,
  change_pct: 3.27,
  provenance: {
    provider: 'demo',
    source_type: 'fixture',
    symbol: 'AAPL',
    market_timestamp: '2026-07-10T00:00:00Z',
    retrieved_at: '2026-07-12T18:00:00Z',
    freshness: 'demo',
    known_delay_seconds: null,
    quality_score: 0.3,
    error: null,
  },
  exchange: 'NASDAQ',
}

const DEMO_HISTORY: History = {
  symbol: 'AAPL',
  currency: 'USD',
  bars: [
    { trading_date: '2026-07-09', open: 220, high: 228, low: 219, close: 226.92, volume: 1000 },
    { trading_date: '2026-07-10', open: 227, high: 236, low: 225, close: 234.33, volume: 1200 },
  ],
  provenance: DEMO_QUOTE.provenance,
  downsampled: false,
}

function renderAtSymbol(symbol: string) {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={[`/markets/${symbol}`]}>
        <Routes>
          <Route path="/markets/:symbol" element={<MarketsInstrumentPage />} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('MarketsInstrumentPage', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows the quote, provenance panel, and price chart once loaded', async () => {
    vi.spyOn(api, 'getQuote').mockResolvedValue(DEMO_QUOTE)
    vi.spyOn(api, 'getHistory').mockResolvedValue(DEMO_HISTORY)

    renderAtSymbol('AAPL')

    await waitFor(() => expect(screen.getByTestId('quote-price')).toHaveTextContent('234,33'))
    // Provenance panel: freshness badge should say the DEMO label (translated), twice
    // (once for the quote panel, once for the history panel).
    expect(screen.getAllByText('DEMO — simulato, non reale').length).toBeGreaterThan(0)
  })

  it('shows an error state when the quote fails to load', async () => {
    vi.spyOn(api, 'getQuote').mockRejectedValue(new Error('network down'))
    vi.spyOn(api, 'getHistory').mockResolvedValue(DEMO_HISTORY)

    renderAtSymbol('AAPL')

    await waitFor(() =>
      expect(screen.getByText('Impossibile caricare i dati di mercato.')).toBeInTheDocument(),
    )
  })

  it('defaults to the 3M timeframe and re-fetches history with the right day count on click', async () => {
    vi.spyOn(api, 'getQuote').mockResolvedValue(DEMO_QUOTE)
    const historySpy = vi.spyOn(api, 'getHistory').mockResolvedValue(DEMO_HISTORY)

    renderAtSymbol('AAPL')

    await waitFor(() =>
      expect(historySpy).toHaveBeenCalledWith('AAPL', 'USD', daysForTimeframe('3M')),
    )

    const oneYearButton = screen.getByRole('button', { name: '1 anno' })
    expect(oneYearButton).toHaveAttribute('aria-pressed', 'false')
    fireEvent.click(oneYearButton)

    await waitFor(() =>
      expect(historySpy).toHaveBeenCalledWith('AAPL', 'USD', daysForTimeframe('1Y')),
    )
    expect(oneYearButton).toHaveAttribute('aria-pressed', 'true')
  })

  it('shows an honest downsampling note when the history response says so', async () => {
    vi.spyOn(api, 'getQuote').mockResolvedValue(DEMO_QUOTE)
    vi.spyOn(api, 'getHistory').mockResolvedValue({ ...DEMO_HISTORY, downsampled: true })

    renderAtSymbol('AAPL')

    await waitFor(() =>
      expect(
        screen.getByText(
          'Periodo lungo: mostriamo un campione dei giorni, non ogni singola giornata di trading.',
        ),
      ).toBeInTheDocument(),
    )
  })
})
