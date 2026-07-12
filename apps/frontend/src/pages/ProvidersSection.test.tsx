import type { ProviderStatus } from '@meridian/shared/types'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { renderWithProviders } from '../test/renderWithProviders'
import { ProvidersSection } from './ProvidersSection'

const DEMO_STATUS: ProviderStatus = {
  provider_name: 'demo',
  enabled: true,
  has_api_key: false,
  status: 'unknown',
  last_success_at: null,
  last_error_at: null,
  last_error_message: null,
  requests_today: 0,
  daily_quota: null,
  quota_reset_at: null,
}

const ALPHA_VANTAGE_NOT_CONFIGURED: ProviderStatus = {
  provider_name: 'alpha_vantage',
  enabled: false,
  has_api_key: false,
  status: 'unknown',
  last_success_at: null,
  last_error_at: null,
  last_error_message: null,
  requests_today: 0,
  daily_quota: 25,
  quota_reset_at: '2026-07-13T00:00:00Z',
}

const ALPHA_VANTAGE_CONFIGURED: ProviderStatus = {
  ...ALPHA_VANTAGE_NOT_CONFIGURED,
  enabled: true,
  has_api_key: true,
  status: 'ok',
  requests_today: 3,
  last_success_at: '2026-07-12T18:00:00Z',
}

describe('ProvidersSection', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows provider status and quota for both providers', async () => {
    vi.spyOn(api, 'listProviders').mockResolvedValue([DEMO_STATUS, ALPHA_VANTAGE_NOT_CONFIGURED])
    vi.spyOn(api, 'getCacheStats').mockResolvedValue({
      total_points: 0,
      oldest_retrieved_at: null,
      newest_retrieved_at: null,
    })

    renderWithProviders(<ProvidersSection />)

    await waitFor(() => expect(screen.getByText('Dati demo')).toBeInTheDocument())
    expect(screen.getByText('Alpha Vantage')).toBeInTheDocument()
    expect(screen.getByText('0 / 25')).toBeInTheDocument()
  })

  it('saves an API key and shows the connection test result', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listProviders').mockResolvedValue([DEMO_STATUS, ALPHA_VANTAGE_NOT_CONFIGURED])
    vi.spyOn(api, 'getCacheStats').mockResolvedValue({
      total_points: 0,
      oldest_retrieved_at: null,
      newest_retrieved_at: null,
    })
    const updateSpy = vi
      .spyOn(api, 'updateProviderConfiguration')
      .mockResolvedValue(ALPHA_VANTAGE_CONFIGURED)
    vi.spyOn(api, 'testProviderConnection').mockResolvedValue({
      ok: true,
      message: 'Connection successful.',
    })

    renderWithProviders(<ProvidersSection />)
    await waitFor(() => expect(screen.getByText('Alpha Vantage')).toBeInTheDocument())

    await user.type(screen.getByLabelText('Chiave API'), 'my-real-key')
    await user.click(screen.getByRole('button', { name: 'Salva' }))

    await waitFor(() =>
      expect(updateSpy).toHaveBeenCalledWith('alpha_vantage', {
        api_key: 'my-real-key',
        enabled: true,
      }),
    )
  })

  it('shows a failure message from a failed connection test', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listProviders').mockResolvedValue([DEMO_STATUS, ALPHA_VANTAGE_CONFIGURED])
    vi.spyOn(api, 'getCacheStats').mockResolvedValue({
      total_points: 5,
      oldest_retrieved_at: '2026-07-01T00:00:00Z',
      newest_retrieved_at: '2026-07-12T00:00:00Z',
    })
    vi.spyOn(api, 'testProviderConnection').mockResolvedValue({
      ok: false,
      message: 'Alpha Vantage rate limit: 25 requests per day.',
    })

    renderWithProviders(<ProvidersSection />)
    await waitFor(() => expect(screen.getByText('Alpha Vantage')).toBeInTheDocument())

    await user.click(screen.getByRole('button', { name: 'Testa connessione' }))

    await waitFor(() =>
      expect(
        screen.getByText('Connessione fallita: Alpha Vantage rate limit: 25 requests per day.'),
      ).toBeInTheDocument(),
    )
  })

  it('clears the cache after confirmation', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'listProviders').mockResolvedValue([DEMO_STATUS, ALPHA_VANTAGE_CONFIGURED])
    vi.spyOn(api, 'getCacheStats').mockResolvedValue({
      total_points: 5,
      oldest_retrieved_at: '2026-07-01T00:00:00Z',
      newest_retrieved_at: '2026-07-12T00:00:00Z',
    })
    const clearSpy = vi.spyOn(api, 'clearCache').mockResolvedValue({ cleared: 5 })
    vi.spyOn(window, 'confirm').mockReturnValue(true)

    renderWithProviders(<ProvidersSection />)
    await waitFor(() => expect(screen.getByText('5')).toBeInTheDocument())

    await user.click(screen.getByRole('button', { name: 'Svuota cache' }))

    await waitFor(() => expect(clearSpy).toHaveBeenCalled())
    expect(screen.getByText('Svuotati 5 punti dati in cache.')).toBeInTheDocument()
  })
})
