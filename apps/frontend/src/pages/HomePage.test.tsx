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

describe('HomePage', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows a loading skeleton while health is pending', () => {
    vi.spyOn(api, 'getHealth').mockReturnValue(new Promise(() => {}))

    renderWithProviders(<HomePage />)

    expect(screen.getByTestId('home-status-loading')).toBeInTheDocument()
  })

  it('shows system status once health resolves', async () => {
    vi.spyOn(api, 'getHealth').mockResolvedValue(HEALTH_OK)

    renderWithProviders(<HomePage />)

    await waitFor(() => expect(screen.getByText('0.1.0')).toBeInTheDocument())
    expect(screen.getAllByText('ok')).toHaveLength(2) // backend + database status
  })

  it('shows an error state with a retry action when health fails', async () => {
    vi.spyOn(api, 'getHealth').mockRejectedValue(new Error('network down'))

    renderWithProviders(<HomePage />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
    expect(screen.getByRole('button', { name: 'Riprova' })).toBeInTheDocument()
  })

  it('renders the welcome title in Italian by default and switches to English', async () => {
    vi.spyOn(api, 'getHealth').mockReturnValue(new Promise(() => {}))

    renderWithProviders(<HomePage />)
    expect(screen.getByText('Benvenuto in Meridian')).toBeInTheDocument()

    await i18n.changeLanguage('en')
    expect(screen.getByText('Welcome to Meridian')).toBeInTheDocument()
  })
})
