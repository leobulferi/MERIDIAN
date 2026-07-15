import type { InstrumentSearchResult } from '@meridian/shared/types'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { InstrumentAutocomplete } from './InstrumentAutocomplete'

const RESULTS: InstrumentSearchResult[] = [
  {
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
  },
  {
    symbol: 'ENI.MI',
    name: 'Eni S.p.A.',
    asset_class: 'equity',
    currency: 'EUR',
    exchange: 'Borsa Italiana',
    provenance: {
      provider: 'demo',
      source_type: 'fixture',
      symbol: 'ENI.MI',
      market_timestamp: null,
      retrieved_at: '2026-07-15T08:00:00Z',
      freshness: 'demo',
      known_delay_seconds: null,
      quality_score: 0.3,
      error: null,
    },
  },
]

function Harness() {
  const [selected, setSelected] = useState<InstrumentSearchResult | null>(null)
  return (
    <InstrumentAutocomplete
      label="Instrument"
      selected={selected}
      onSelect={setSelected}
      onClear={() => setSelected(null)}
    />
  )
}

function renderHarness() {
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={queryClient}>
      <Harness />
    </QueryClientProvider>,
  )
}

describe('InstrumentAutocomplete', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('searches (debounced) and shows results with name and exchange', async () => {
    const searchSpy = vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue(RESULTS)

    renderHarness()
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'ferrari' } })

    await waitFor(() => expect(searchSpy).toHaveBeenCalledWith('ferrari'), { timeout: 1000 })
    await waitFor(() => expect(screen.getByText('RACE.MI')).toBeInTheDocument())
    expect(screen.getAllByText('Borsa Italiana').length).toBeGreaterThan(0)
  })

  it('selects a result by click and shows it as a chip with a change-instrument action', async () => {
    vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue(RESULTS)

    renderHarness()
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'ferrari' } })

    const option = await screen.findByText('RACE.MI')
    fireEvent.click(option)

    expect(screen.queryByRole('combobox')).not.toBeInTheDocument()
    expect(screen.getByText('Ferrari N.V.')).toBeInTheDocument()

    fireEvent.click(screen.getByText('Cambia strumento'))
    expect(screen.getByRole('combobox')).toBeInTheDocument()
  })

  it('supports keyboard navigation: ArrowDown then Enter selects the highlighted result', async () => {
    vi.spyOn(api, 'searchMarketInstruments').mockResolvedValue(RESULTS)

    renderHarness()
    const input = screen.getByRole('combobox')
    fireEvent.change(input, { target: { value: 'eni' } })

    await waitFor(() => expect(screen.getByText('ENI.MI')).toBeInTheDocument())

    fireEvent.keyDown(input, { key: 'ArrowDown' })
    fireEvent.keyDown(input, { key: 'Enter' })

    expect(screen.getByText('Eni S.p.A.')).toBeInTheDocument()
  })
})
