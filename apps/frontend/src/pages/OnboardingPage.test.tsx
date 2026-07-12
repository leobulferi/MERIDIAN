import type { FinancialProfileWithSummary } from '@meridian/shared/types'
import { screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import * as api from '../lib/api'
import { renderWithProviders } from '../test/renderWithProviders'
import { OnboardingPage } from './OnboardingPage'

const BLANK_PROFILE: FinancialProfileWithSummary = {
  base_currency: 'EUR',
  country: null,
  age_range: null,
  employment_stability: null,
  net_monthly_income: null,
  essential_monthly_expenses: null,
  emergency_fund_amount: null,
  has_debts: false,
  debts_total_amount: null,
  debts_avg_rate_pct: null,
  initial_capital: null,
  monthly_contribution: null,
  liquidity_needs_months: null,
  horizon_years: null,
  loss_tolerance: null,
  experience_level: null,
  drawdown_reaction: null,
  preferred_asset_classes: [],
  prohibited_asset_classes: [],
  complexity_preference: null,
  dividend_need: false,
  benchmark_preference: null,
  completed: false,
  updated_at: '2026-01-01T00:00:00Z',
  summary: {
    willingness: null,
    ability: null,
    required: null,
    proposed_liquidity_reserve: null,
    inconsistencies: [],
  },
}

const PROFILE_WITH_SUMMARY: FinancialProfileWithSummary = {
  ...BLANK_PROFILE,
  loss_tolerance: 'high',
  emergency_fund_amount: 0,
  summary: {
    willingness: 'high',
    ability: 'low',
    required: 'medium',
    proposed_liquidity_reserve: 2000,
    inconsistencies: [{ code: 'no_emergency_fund_high_risk_tolerance', params: {} }],
  },
}

describe('OnboardingPage', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows a loading skeleton while the profile is pending', () => {
    vi.spyOn(api, 'getProfile').mockReturnValue(new Promise(() => {}))
    vi.spyOn(api, 'listGoals').mockResolvedValue([])

    renderWithProviders(<OnboardingPage />)

    expect(screen.getAllByRole('status').length).toBeGreaterThan(0)
  })

  it('starts on the basics step with Back disabled', async () => {
    vi.spyOn(api, 'getProfile').mockResolvedValue(BLANK_PROFILE)
    vi.spyOn(api, 'listGoals').mockResolvedValue([])

    renderWithProviders(<OnboardingPage />)

    await waitFor(() => expect(screen.getByText('Informazioni di base')).toBeInTheDocument())
    expect(screen.getByRole('button', { name: 'Indietro' })).toBeDisabled()
  })

  it('advances to the next step after saving, and Back returns to the previous step', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getProfile').mockResolvedValue(BLANK_PROFILE)
    vi.spyOn(api, 'listGoals').mockResolvedValue([])
    const updateSpy = vi.spyOn(api, 'updateProfile').mockResolvedValue(BLANK_PROFILE)

    renderWithProviders(<OnboardingPage />)
    await waitFor(() => expect(screen.getByText('Informazioni di base')).toBeInTheDocument())

    await user.click(screen.getByRole('button', { name: 'Avanti' }))

    await waitFor(() => expect(screen.getByText('Rete di sicurezza')).toBeInTheDocument())
    expect(updateSpy).toHaveBeenCalledTimes(1)

    await user.click(screen.getByRole('button', { name: 'Indietro' }))
    expect(screen.getByText('Informazioni di base')).toBeInTheDocument()
  })

  it('shows willingness/ability/required badges and inconsistencies on the summary step', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getProfile').mockResolvedValue(PROFILE_WITH_SUMMARY)
    vi.spyOn(api, 'listGoals').mockResolvedValue([])
    vi.spyOn(api, 'updateProfile').mockResolvedValue(PROFILE_WITH_SUMMARY)

    renderWithProviders(<OnboardingPage />)
    await waitFor(() => expect(screen.getByText('Informazioni di base')).toBeInTheDocument())

    // Basics -> Safety net -> Capital & goals -> Risk profile -> Summary
    for (let i = 0; i < 4; i++) {
      await user.click(screen.getByRole('button', { name: 'Avanti' }))
    }

    await waitFor(() => expect(screen.getByText('Riepilogo')).toBeInTheDocument())
    expect(screen.getByText('Alto')).toBeInTheDocument() // willingness = high
    expect(screen.getByText('Basso')).toBeInTheDocument() // ability = low
    expect(screen.getByText('Medio')).toBeInTheDocument() // required = medium
    expect(
      screen.getByText(/Hai dichiarato di essere a tuo agio con un rischio alto/),
    ).toBeInTheDocument()
  })

  it('finish button saves with completed=true', async () => {
    const user = userEvent.setup()
    vi.spyOn(api, 'getProfile').mockResolvedValue(PROFILE_WITH_SUMMARY)
    vi.spyOn(api, 'listGoals').mockResolvedValue([])
    const updateSpy = vi.spyOn(api, 'updateProfile').mockResolvedValue(PROFILE_WITH_SUMMARY)

    renderWithProviders(<OnboardingPage />)
    await waitFor(() => expect(screen.getByText('Informazioni di base')).toBeInTheDocument())

    for (let i = 0; i < 4; i++) {
      await user.click(screen.getByRole('button', { name: 'Avanti' }))
    }
    await waitFor(() => expect(screen.getByText('Riepilogo')).toBeInTheDocument())

    await user.click(screen.getByRole('button', { name: 'Termina la procedura guidata' }))

    await waitFor(() =>
      expect(updateSpy).toHaveBeenLastCalledWith(expect.objectContaining({ completed: true })),
    )
  })
})
