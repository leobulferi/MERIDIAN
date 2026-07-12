import type {
  ComplexityPreference,
  DrawdownReaction,
  EmploymentStability,
  ExperienceLevel,
  FinancialProfileUpdate,
  LossTolerance,
  RiskLevel,
} from '@meridian/shared/types'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { useNavigate } from 'react-router-dom'

import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { Input } from '../components/ui/Input'
import { PageHeader } from '../components/ui/PageHeader'
import { Select } from '../components/ui/Select'
import { Skeleton } from '../components/ui/Skeleton'
import { Tooltip } from '../components/ui/Tooltip'
import {
  useCreateGoalMutation,
  useDeleteGoalMutation,
  useGoalsQuery,
  useProfileQuery,
  useUpdateProfileMutation,
} from '../lib/queries'

const STEPS = ['basics', 'safetyNet', 'capitalGoals', 'riskProfile', 'summary'] as const
type Step = (typeof STEPS)[number]

const ASSET_CLASS_OPTIONS = [
  'equity',
  'etf',
  'bond',
  'fund',
  'crypto',
  'cash',
  'commodity',
  'other',
] as const

type FormState = FinancialProfileUpdate

function numberOrUndefined(value: string): number | undefined {
  if (value.trim() === '') return undefined
  const parsed = Number(value)
  return Number.isNaN(parsed) ? undefined : parsed
}

function TooltipLabel({ label, tooltip }: { label: string; tooltip: string }) {
  return (
    <Tooltip content={tooltip}>
      <span className="cursor-help text-sm font-medium text-text underline decoration-dotted underline-offset-2">
        {label}
      </span>
    </Tooltip>
  )
}

export function OnboardingPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const profileQuery = useProfileQuery()
  const updateMutation = useUpdateProfileMutation()
  const goalsQuery = useGoalsQuery()
  const createGoalMutation = useCreateGoalMutation()
  const deleteGoalMutation = useDeleteGoalMutation()

  const [stepIndex, setStepIndex] = useState(0)
  const [form, setForm] = useState<FormState | null>(null)
  const [goalName, setGoalName] = useState('')
  const [goalAmount, setGoalAmount] = useState('')
  const [goalDate, setGoalDate] = useState('')

  useEffect(() => {
    const profile = profileQuery.data
    if (profile && !form) {
      setForm({
        base_currency: profile.base_currency,
        country: profile.country,
        age_range: profile.age_range,
        employment_stability: profile.employment_stability,
        net_monthly_income: profile.net_monthly_income,
        essential_monthly_expenses: profile.essential_monthly_expenses,
        emergency_fund_amount: profile.emergency_fund_amount,
        has_debts: profile.has_debts,
        debts_total_amount: profile.debts_total_amount,
        debts_avg_rate_pct: profile.debts_avg_rate_pct,
        initial_capital: profile.initial_capital,
        monthly_contribution: profile.monthly_contribution,
        liquidity_needs_months: profile.liquidity_needs_months,
        horizon_years: profile.horizon_years,
        loss_tolerance: profile.loss_tolerance,
        experience_level: profile.experience_level,
        drawdown_reaction: profile.drawdown_reaction,
        preferred_asset_classes: profile.preferred_asset_classes,
        prohibited_asset_classes: profile.prohibited_asset_classes,
        complexity_preference: profile.complexity_preference,
        dividend_need: profile.dividend_need,
        benchmark_preference: profile.benchmark_preference,
      })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [profileQuery.data])

  if (profileQuery.isLoading || !form) {
    return (
      <>
        <PageHeader title={t('onboarding.title')} />
        <Card className="flex flex-col gap-3">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </Card>
      </>
    )
  }

  if (profileQuery.isError) {
    return (
      <>
        <PageHeader title={t('onboarding.title')} />
        <ErrorState title={t('onboarding.saveError')} />
      </>
    )
  }

  const step: Step = STEPS[stepIndex] ?? STEPS[0]

  function set<K extends keyof FormState>(key: K, value: FormState[K]) {
    setForm((current) => (current ? { ...current, [key]: value } : current))
  }

  function toggleAssetClass(
    list: 'preferred_asset_classes' | 'prohibited_asset_classes',
    value: string,
  ) {
    setForm((current) => {
      if (!current) return current
      const existing = current[list] ?? []
      const next = existing.includes(value)
        ? existing.filter((item) => item !== value)
        : [...existing, value]
      return { ...current, [list]: next }
    })
  }

  function persistAndAdvance() {
    if (!form) return
    updateMutation.mutate(form, {
      onSuccess: () => setStepIndex((i) => Math.min(i + 1, STEPS.length - 1)),
    })
  }

  function goBack() {
    setStepIndex((i) => Math.max(i - 1, 0))
  }

  function handleAddGoal() {
    const targetAmount = numberOrUndefined(goalAmount)
    if (!goalName.trim() || !targetAmount) return
    createGoalMutation.mutate(
      { name: goalName.trim(), target_amount: targetAmount, target_date: goalDate || null },
      {
        onSuccess: () => {
          setGoalName('')
          setGoalAmount('')
          setGoalDate('')
        },
      },
    )
  }

  function handleFinish() {
    updateMutation.mutate({ ...form, completed: true }, { onSuccess: () => navigate('/portfolio') })
  }

  return (
    <>
      <PageHeader
        title={t('onboarding.title')}
        description={t('onboarding.stepOf', { current: stepIndex + 1, total: STEPS.length })}
      />
      <Card className="mb-6">
        <p className="text-sm text-text-muted">{t('onboarding.intro')}</p>
      </Card>

      <Card className="mb-6">
        <h2 className="mb-4 text-base font-semibold text-text">{t(`onboarding.steps.${step}`)}</h2>

        {step === 'basics' && (
          <div className="flex flex-col gap-4">
            <Input
              label={t('onboarding.fields.country')}
              value={form.country ?? ''}
              onChange={(e) => set('country', e.target.value || undefined)}
            />
            <Input
              label={t('onboarding.fields.ageRange')}
              placeholder="26-35"
              value={form.age_range ?? ''}
              onChange={(e) => set('age_range', e.target.value || undefined)}
            />
            <Select
              label={t('onboarding.fields.employmentStability')}
              value={form.employment_stability ?? ''}
              onChange={(e) =>
                set(
                  'employment_stability',
                  (e.target.value || undefined) as EmploymentStability | undefined,
                )
              }
            >
              <option value="">{t('common.notSet')}</option>
              <option value="stable">{t('onboarding.fields.employmentStability_stable')}</option>
              <option value="variable">
                {t('onboarding.fields.employmentStability_variable')}
              </option>
              <option value="unstable">
                {t('onboarding.fields.employmentStability_unstable')}
              </option>
            </Select>
            <Input
              type="number"
              label={t('onboarding.fields.netMonthlyIncome')}
              value={form.net_monthly_income ?? ''}
              onChange={(e) => set('net_monthly_income', numberOrUndefined(e.target.value))}
            />
            <Input
              type="number"
              label={t('onboarding.fields.essentialMonthlyExpenses')}
              value={form.essential_monthly_expenses ?? ''}
              onChange={(e) => set('essential_monthly_expenses', numberOrUndefined(e.target.value))}
            />
          </div>
        )}

        {step === 'safetyNet' && (
          <div className="flex flex-col gap-4">
            <div>
              <TooltipLabel
                label={t('onboarding.fields.emergencyFundAmount')}
                tooltip={t('onboarding.fields.emergencyFundAmountTooltip')}
              />
              <input
                type="number"
                className="mt-1.5 w-full rounded-control border border-border bg-bg px-3 py-2 text-sm text-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
                value={form.emergency_fund_amount ?? ''}
                onChange={(e) => set('emergency_fund_amount', numberOrUndefined(e.target.value))}
              />
            </div>
            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                className="h-5 w-5 accent-accent"
                checked={form.has_debts ?? false}
                onChange={(e) => set('has_debts', e.target.checked)}
              />
              <span className="text-sm font-medium text-text">
                {t('onboarding.fields.hasDebts')}
              </span>
            </label>
            {form.has_debts && (
              <>
                <Input
                  type="number"
                  label={t('onboarding.fields.debtsTotalAmount')}
                  value={form.debts_total_amount ?? ''}
                  onChange={(e) => set('debts_total_amount', numberOrUndefined(e.target.value))}
                />
                <Input
                  type="number"
                  label={t('onboarding.fields.debtsAvgRatePct')}
                  value={form.debts_avg_rate_pct ?? ''}
                  onChange={(e) => set('debts_avg_rate_pct', numberOrUndefined(e.target.value))}
                />
              </>
            )}
            <Input
              type="number"
              label={t('onboarding.fields.liquidityNeedsMonths')}
              value={form.liquidity_needs_months ?? ''}
              onChange={(e) => set('liquidity_needs_months', numberOrUndefined(e.target.value))}
            />
          </div>
        )}

        {step === 'capitalGoals' && (
          <div className="flex flex-col gap-4">
            <Input
              type="number"
              label={t('onboarding.fields.initialCapital')}
              value={form.initial_capital ?? ''}
              onChange={(e) => set('initial_capital', numberOrUndefined(e.target.value))}
            />
            <Input
              type="number"
              label={t('onboarding.fields.monthlyContribution')}
              value={form.monthly_contribution ?? ''}
              onChange={(e) => set('monthly_contribution', numberOrUndefined(e.target.value))}
            />
            <div>
              <TooltipLabel
                label={t('onboarding.fields.horizonYears')}
                tooltip={t('onboarding.fields.horizonYearsTooltip')}
              />
              <input
                type="number"
                className="mt-1.5 w-full rounded-control border border-border bg-bg px-3 py-2 text-sm text-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
                value={form.horizon_years ?? ''}
                onChange={(e) => set('horizon_years', numberOrUndefined(e.target.value))}
              />
            </div>

            <div className="border-t border-border pt-4">
              <h3 className="mb-2 text-sm font-semibold text-text">
                {t('onboarding.goalsListTitle')}
              </h3>
              {goalsQuery.data && goalsQuery.data.length > 0 ? (
                <ul className="mb-3 flex flex-col gap-2">
                  {goalsQuery.data.map((goal) => (
                    <li
                      key={goal.id}
                      className="flex items-center justify-between rounded-control bg-bg px-3 py-2 text-sm"
                    >
                      <span>
                        {goal.name} — {goal.target_amount}
                        {goal.target_date ? ` (${goal.target_date})` : ''}
                      </span>
                      <Button
                        variant="ghost"
                        size="sm"
                        onClick={() => deleteGoalMutation.mutate(goal.id)}
                      >
                        {t('common.delete')}
                      </Button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mb-3 text-sm text-text-muted">{t('onboarding.noGoals')}</p>
              )}
              <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
                <Input
                  label={t('onboarding.fields.goalName')}
                  value={goalName}
                  onChange={(e) => setGoalName(e.target.value)}
                />
                <Input
                  type="number"
                  label={t('onboarding.fields.goalTargetAmount')}
                  value={goalAmount}
                  onChange={(e) => setGoalAmount(e.target.value)}
                />
                <Input
                  type="date"
                  label={t('onboarding.fields.goalTargetDate')}
                  value={goalDate}
                  onChange={(e) => setGoalDate(e.target.value)}
                />
                <Button variant="secondary" onClick={handleAddGoal}>
                  {t('onboarding.addGoal')}
                </Button>
              </div>
            </div>
          </div>
        )}

        {step === 'riskProfile' && (
          <div className="flex flex-col gap-4">
            <div>
              <TooltipLabel
                label={t('onboarding.fields.lossTolerance')}
                tooltip={t('onboarding.fields.lossToleranceTooltip')}
              />
              <select
                className="mt-1.5 w-full rounded-control border border-border bg-bg px-3 py-2 text-sm text-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
                value={form.loss_tolerance ?? ''}
                onChange={(e) =>
                  set('loss_tolerance', (e.target.value || undefined) as LossTolerance | undefined)
                }
              >
                <option value="">{t('common.notSet')}</option>
                <option value="low">{t('onboarding.fields.lossTolerance_low')}</option>
                <option value="medium">{t('onboarding.fields.lossTolerance_medium')}</option>
                <option value="high">{t('onboarding.fields.lossTolerance_high')}</option>
              </select>
            </div>

            <Select
              label={t('onboarding.fields.experienceLevel')}
              value={form.experience_level ?? ''}
              onChange={(e) =>
                set(
                  'experience_level',
                  (e.target.value || undefined) as ExperienceLevel | undefined,
                )
              }
            >
              <option value="">{t('common.notSet')}</option>
              <option value="none">{t('onboarding.fields.experienceLevel_none')}</option>
              <option value="basic">{t('onboarding.fields.experienceLevel_basic')}</option>
              <option value="intermediate">
                {t('onboarding.fields.experienceLevel_intermediate')}
              </option>
              <option value="advanced">{t('onboarding.fields.experienceLevel_advanced')}</option>
            </Select>

            <div>
              <TooltipLabel
                label={t('onboarding.fields.drawdownReaction')}
                tooltip={t('onboarding.fields.drawdownReactionTooltip')}
              />
              <select
                className="mt-1.5 w-full rounded-control border border-border bg-bg px-3 py-2 text-sm text-text focus-visible:outline focus-visible:outline-2 focus-visible:outline-accent"
                value={form.drawdown_reaction ?? ''}
                onChange={(e) =>
                  set(
                    'drawdown_reaction',
                    (e.target.value || undefined) as DrawdownReaction | undefined,
                  )
                }
              >
                <option value="">{t('common.notSet')}</option>
                <option value="sell_all">{t('onboarding.fields.drawdownReaction_sell_all')}</option>
                <option value="sell_some">
                  {t('onboarding.fields.drawdownReaction_sell_some')}
                </option>
                <option value="do_nothing">
                  {t('onboarding.fields.drawdownReaction_do_nothing')}
                </option>
                <option value="buy_more">{t('onboarding.fields.drawdownReaction_buy_more')}</option>
              </select>
            </div>

            <Select
              label={t('onboarding.fields.complexityPreference')}
              value={form.complexity_preference ?? ''}
              onChange={(e) =>
                set(
                  'complexity_preference',
                  (e.target.value || undefined) as ComplexityPreference | undefined,
                )
              }
            >
              <option value="">{t('common.notSet')}</option>
              <option value="simple">{t('onboarding.fields.complexityPreference_simple')}</option>
              <option value="moderate">
                {t('onboarding.fields.complexityPreference_moderate')}
              </option>
              <option value="advanced">
                {t('onboarding.fields.complexityPreference_advanced')}
              </option>
            </Select>

            <label className="flex items-center gap-3">
              <input
                type="checkbox"
                className="h-5 w-5 accent-accent"
                checked={form.dividend_need ?? false}
                onChange={(e) => set('dividend_need', e.target.checked)}
              />
              <span className="text-sm font-medium text-text">
                {t('onboarding.fields.dividendNeed')}
              </span>
            </label>

            <Input
              label={t('onboarding.fields.benchmarkPreference')}
              value={form.benchmark_preference ?? ''}
              onChange={(e) => set('benchmark_preference', e.target.value || undefined)}
            />

            <div>
              <p className="mb-2 text-sm font-medium text-text">
                {t('onboarding.fields.preferredAssetClasses')}
              </p>
              <div className="flex flex-wrap gap-2">
                {ASSET_CLASS_OPTIONS.map((ac) => (
                  <button
                    key={ac}
                    type="button"
                    onClick={() => toggleAssetClass('preferred_asset_classes', ac)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                      form.preferred_asset_classes?.includes(ac)
                        ? 'border-accent/30 bg-accent/15 text-accent-soft'
                        : 'border-border bg-surface text-text-muted hover:bg-surface-hover'
                    }`}
                  >
                    {t(`onboarding.fields.assetClass_${ac}`)}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <p className="mb-2 text-sm font-medium text-text">
                {t('onboarding.fields.prohibitedAssetClasses')}
              </p>
              <div className="flex flex-wrap gap-2">
                {ASSET_CLASS_OPTIONS.map((ac) => (
                  <button
                    key={ac}
                    type="button"
                    onClick={() => toggleAssetClass('prohibited_asset_classes', ac)}
                    className={`rounded-full border px-3 py-1 text-xs font-medium transition-colors ${
                      form.prohibited_asset_classes?.includes(ac)
                        ? 'border-danger/30 bg-danger/15 text-danger'
                        : 'border-border bg-surface text-text-muted hover:bg-surface-hover'
                    }`}
                  >
                    {t(`onboarding.fields.assetClass_${ac}`)}
                  </button>
                ))}
              </div>
            </div>
          </div>
        )}

        {step === 'summary' && <SummaryStep />}

        {updateMutation.isError && (
          <p className="mt-4 text-sm text-danger">{t('onboarding.saveError')}</p>
        )}
      </Card>

      <div className="flex items-center justify-between">
        <Button variant="secondary" onClick={goBack} disabled={stepIndex === 0}>
          {t('common.back')}
        </Button>
        {step === 'summary' ? (
          <Button onClick={handleFinish} disabled={updateMutation.isPending}>
            {t('onboarding.summary.finishAction')}
          </Button>
        ) : (
          <Button onClick={persistAndAdvance} disabled={updateMutation.isPending}>
            {t('common.next')}
          </Button>
        )}
      </div>
    </>
  )
}

function riskBadgeVariant(level: RiskLevel): 'success' | 'warning' | 'danger' {
  if (level === 'low') return 'success'
  if (level === 'medium') return 'warning'
  return 'danger'
}

function SummaryStep() {
  const { t } = useTranslation()
  const profileQuery = useProfileQuery()
  const summary = profileQuery.data?.summary

  if (!summary) return <Skeleton className="h-24 w-full" />

  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm text-text-muted">{t('onboarding.summary.editLater')}</p>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        {(
          [
            ['willingness', summary.willingness, t('onboarding.summary.willingnessExplain')],
            ['ability', summary.ability, t('onboarding.summary.abilityExplain')],
            ['required', summary.required, t('onboarding.summary.requiredExplain')],
          ] as const
        ).map(([key, value, explain]) => (
          <div key={key} className="rounded-control bg-bg p-3">
            <TooltipLabel label={t(`onboarding.summary.${key}`)} tooltip={explain} />
            <div className="mt-2">
              {value ? (
                <Badge variant={riskBadgeVariant(value)}>
                  {t(`onboarding.summary.riskLevel_${value}`)}
                </Badge>
              ) : (
                <span className="text-xs text-text-faint">
                  {t('onboarding.summary.notEnoughData')}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>

      {summary.proposed_liquidity_reserve !== null && (
        <div className="rounded-control bg-bg p-3">
          <TooltipLabel
            label={t('onboarding.summary.liquidityReserve')}
            tooltip={t('onboarding.summary.liquidityReserveExplain')}
          />
          <p className="mt-1 text-lg font-semibold text-text">
            {summary.proposed_liquidity_reserve.toFixed(2)}
          </p>
        </div>
      )}

      <div>
        <h3 className="mb-2 text-sm font-semibold text-text">
          {t('onboarding.summary.inconsistenciesTitle')}
        </h3>
        {summary.inconsistencies.length === 0 ? (
          <p className="text-sm text-text-muted">{t('onboarding.summary.noInconsistencies')}</p>
        ) : (
          <ul className="flex flex-col gap-2">
            {summary.inconsistencies.map((item, index) => (
              <li
                key={index}
                className="rounded-control border border-warning/30 bg-warning/5 px-3 py-2 text-sm text-text"
              >
                {t(`onboarding.summary.inconsistency_${item.code}`, item.params)}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
