import type { GainersResponse } from '@meridian/shared/types'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { TopGainersCard } from './TopGainersCard'

const GAINERS: GainersResponse = {
  items: [
    {
      symbol: 'RACE.MI',
      name: 'Ferrari N.V.',
      exchange: 'Borsa Italiana',
      currency: 'EUR',
      change_pct: 8.5,
      latest_price: 410.2,
      provenance: {
        provider: 'demo',
        source_type: 'fixture',
        symbol: 'RACE.MI',
        market_timestamp: '2026-07-14T00:00:00Z',
        retrieved_at: '2026-07-15T08:00:00Z',
        freshness: 'demo',
        known_delay_seconds: null,
        quality_score: 0.3,
        error: null,
      },
    },
    {
      symbol: 'TSLA',
      name: 'Tesla Inc.',
      exchange: 'NASDAQ',
      currency: 'USD',
      change_pct: -3.2,
      latest_price: 245.1,
      provenance: {
        provider: 'demo',
        source_type: 'fixture',
        symbol: 'TSLA',
        market_timestamp: '2026-07-14T00:00:00Z',
        retrieved_at: '2026-07-15T08:00:00Z',
        freshness: 'demo',
        known_delay_seconds: null,
        quality_score: 0.3,
        error: null,
      },
    },
  ],
  universe_size: 8,
  trading_days: 5,
}

function renderCard() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <TopGainersCard />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}

describe('TopGainersCard', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('renders ranked gainers with exchange, signed change, and the universe-size note', async () => {
    vi.spyOn(api, 'getTopGainers').mockResolvedValue(GAINERS)

    renderCard()

    await waitFor(() => expect(screen.getByText('RACE.MI')).toBeInTheDocument())
    expect(screen.getByText('Ferrari N.V.')).toBeInTheDocument()
    expect(screen.getByText('(Borsa Italiana)')).toBeInTheDocument()
    expect(screen.getByText('+8,5%')).toBeInTheDocument()
    expect(screen.getByText('-3,2%')).toBeInTheDocument()
    expect(
      screen.getByText(
        "Classifica calcolata solo sull'universo monitorato da Meridian (8 strumenti), non sull'intero mercato.",
      ),
    ).toBeInTheDocument()
  })

  it('shows an empty message when there are no gainers', async () => {
    vi.spyOn(api, 'getTopGainers').mockResolvedValue({
      items: [],
      universe_size: 8,
      trading_days: 5,
    })

    renderCard()

    await waitFor(() =>
      expect(screen.getByText('Nessun dato disponibile al momento.')).toBeInTheDocument(),
    )
  })

  it('shows an error state when the ranking fails to load', async () => {
    vi.spyOn(api, 'getTopGainers').mockRejectedValue(new Error('network down'))

    renderCard()

    await waitFor(() =>
      expect(screen.getByText('Impossibile caricare la classifica.')).toBeInTheDocument(),
    )
  })
})
