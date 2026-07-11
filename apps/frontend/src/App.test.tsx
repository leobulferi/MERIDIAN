import { screen } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import App from './App'
import i18n from './i18n'
import * as api from './lib/api'
import { renderWithProviders } from './test/renderWithProviders'

function pending<T>(): Promise<T> {
  return new Promise(() => {})
}

describe('App navigation', () => {
  beforeEach(async () => {
    vi.spyOn(api, 'getHealth').mockReturnValue(pending())
    vi.spyOn(api, 'getSettings').mockReturnValue(pending())
    vi.spyOn(api, 'getDiagnostics').mockReturnValue(pending())
    await i18n.changeLanguage('it')
  })

  it('renders the Home page at /', () => {
    renderWithProviders(<App />, { route: '/' })
    expect(screen.getByText('Benvenuto in Meridian')).toBeInTheDocument()
  })

  it('renders the Settings page at /settings', () => {
    renderWithProviders(<App />, { route: '/settings' })
    expect(screen.getByRole('heading', { name: 'Impostazioni' })).toBeInTheDocument()
  })

  it.each([
    ['/portfolio', 'Portafoglio'],
    ['/markets', 'Mercati'],
    ['/learn', 'Impara'],
  ])('renders the coming-later placeholder at %s', (route, expectedTitle) => {
    renderWithProviders(<App />, { route })
    expect(screen.getByRole('heading', { name: expectedTitle })).toBeInTheDocument()
    expect(screen.getByText('Disponibile in una versione futura')).toBeInTheDocument()
  })
})
