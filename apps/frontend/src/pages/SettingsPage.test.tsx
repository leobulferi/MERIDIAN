import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import * as api from '../lib/api'
import { renderWithProviders } from '../test/renderWithProviders'
import { SettingsPage } from './SettingsPage'

const BASE_SETTINGS = {
  language: 'it' as const,
  base_currency: 'EUR',
  theme: 'dark' as const,
  low_resource_mode: true,
  demo_mode: true,
  updated_at: '2026-01-01T00:00:00Z',
}

const BASE_DIAGNOSTICS = {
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
  environment: 'development',
  low_resource_mode: true,
  python_version: '3.14.0',
  platform: 'test-platform',
  network: { backend: 'http://192.168.1.1:8000', frontend: 'http://192.168.1.1:5173' },
  iphone_access_hint: 'Open the frontend URL on your iPhone.',
}

describe('SettingsPage', () => {
  beforeEach(() => {
    // SettingsPage always renders <ProvidersSection>, which fires its own queries —
    // its behavior has its own dedicated test file (ProvidersSection.test.tsx). Keep
    // it pending here so it never touches the network or adds extra checkboxes,
    // isolating these tests to SettingsPage's own fields.
    vi.spyOn(api, 'listProviders').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'getCacheStats').mockReturnValue(new Promise(() => {}))
  })

  afterEach(() => {
    vi.restoreAllMocks()
  })

  it('loads and displays the current settings', async () => {
    vi.spyOn(api, 'getSettings').mockResolvedValue(BASE_SETTINGS)
    vi.spyOn(api, 'getDiagnostics').mockResolvedValue(BASE_DIAGNOSTICS)

    renderWithProviders(<SettingsPage />)

    await waitFor(() => expect(screen.getByDisplayValue('EUR')).toBeInTheDocument())
    const checkboxes = screen.getAllByRole('checkbox') as HTMLInputElement[]
    expect(checkboxes).toHaveLength(2)
    expect(checkboxes[0]?.checked).toBe(true) // low_resource_mode
    expect(checkboxes[1]?.checked).toBe(true) // demo_mode
  })

  it('toggles demo mode and saves the change with the update mutation', async () => {
    vi.spyOn(api, 'getSettings').mockResolvedValue(BASE_SETTINGS)
    vi.spyOn(api, 'getDiagnostics').mockResolvedValue(BASE_DIAGNOSTICS)
    const updateSpy = vi
      .spyOn(api, 'updateSettings')
      .mockResolvedValue({ ...BASE_SETTINGS, demo_mode: false })

    renderWithProviders(<SettingsPage />)

    await waitFor(() => expect(screen.getAllByRole('checkbox')).toHaveLength(2))
    const [, demoCheckbox] = screen.getAllByRole('checkbox')
    fireEvent.click(demoCheckbox!)

    fireEvent.click(screen.getByRole('button', { name: 'Salva impostazioni' }))

    await waitFor(() =>
      expect(updateSpy).toHaveBeenCalledWith(expect.objectContaining({ demo_mode: false })),
    )
    expect(await screen.findByText('Impostazioni salvate.')).toBeInTheDocument()
  })

  it('shows an error state when settings fail to load', async () => {
    vi.spyOn(api, 'getSettings').mockRejectedValue(new Error('network down'))
    vi.spyOn(api, 'getDiagnostics').mockReturnValue(new Promise(() => {}))

    renderWithProviders(<SettingsPage />)

    expect(await screen.findByRole('alert')).toBeInTheDocument()
  })

  it('renders diagnostics network info once loaded', async () => {
    vi.spyOn(api, 'getSettings').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'getDiagnostics').mockResolvedValue(BASE_DIAGNOSTICS)

    renderWithProviders(<SettingsPage />)

    expect(await screen.findByText('http://192.168.1.1:8000')).toBeInTheDocument()
    expect(screen.getByText('http://192.168.1.1:5173')).toBeInTheDocument()
  })
})
