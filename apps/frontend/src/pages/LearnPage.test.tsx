import type { GlossaryEntry } from '@meridian/shared/types'
import { fireEvent, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { renderWithProviders } from '../test/renderWithProviders'
import { LearnPage } from './LearnPage'

const GLOSSARY: GlossaryEntry[] = [
  { term_id: 'volatility', category: 'risk', formula: 'stdev(returns) * sqrt(252)' },
  { term_id: 'return', category: 'returns', formula: '(P1 - P0) / P0' },
]

describe('LearnPage', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('groups terms by category and expands to show the full explanation', async () => {
    vi.spyOn(api, 'getGlossary').mockResolvedValue(GLOSSARY)

    renderWithProviders(<LearnPage />)

    await waitFor(() => expect(screen.getByText('Rendimenti')).toBeInTheDocument())
    expect(screen.getByText('Rischio')).toBeInTheDocument()
    expect(screen.getByText('Volatilità')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Volatilità/ }))
    expect(
      screen.getByText(
        'Quanto oscilla il prezzo di un investimento nel tempo — una misura comune di rischio.',
      ),
    ).toBeInTheDocument()
    expect(screen.getByText(/stdev\(returns\) \* sqrt\(252\)/)).toBeInTheDocument()
  })

  it('shows an error state when the glossary fails to load', async () => {
    vi.spyOn(api, 'getGlossary').mockRejectedValue(new Error('network down'))

    renderWithProviders(<LearnPage />)

    await waitFor(() => expect(screen.getByRole('alert')).toBeInTheDocument())
  })
})
