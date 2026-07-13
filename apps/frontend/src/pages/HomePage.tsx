import type { Language } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'

import { ProvenanceBadge } from '../components/ProvenanceBadge'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { PageHeader } from '../components/ui/PageHeader'
import { Skeleton } from '../components/ui/Skeleton'
import { formatCurrency, formatDate, formatNumber } from '../lib/format'
import {
  useDashboardQuery,
  useDecisionsQuery,
  useHealthQuery,
  usePortfolioAnalysisQuery,
  usePortfoliosQuery,
} from '../lib/queries'

function statusBadgeVariant(status: 'ok' | 'degraded'): 'success' | 'warning' {
  return status === 'ok' ? 'success' : 'warning'
}

const ACTION_VARIANT: Record<string, 'success' | 'warning' | 'danger' | 'neutral'> = {
  buy: 'success',
  buy_gradually: 'success',
  hold: 'neutral',
  reduce: 'warning',
  sell: 'danger',
  avoid: 'danger',
  wait: 'neutral',
}

const CONCENTRATION_FLAG_THRESHOLD_PCT = 50
const VOLATILITY_FLAG_THRESHOLD_PCT = 35

function HomeDecisionsSummary() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const portfoliosQuery = usePortfoliosQuery()
  const portfolioId = portfoliosQuery.data?.items[0]?.id ?? -1
  const decisionsQuery = useDecisionsQuery(portfolioId)
  const analysisQuery = usePortfolioAnalysisQuery(portfolioId)

  if (portfolioId < 0) return null

  const decisions = decisionsQuery.data ?? []
  const topDecisions = [...decisions]
    .sort((a, b) => b.confidence.overall - a.confidence.overall)
    .slice(0, 3)

  const riskFlags: { code: string; params?: Record<string, string> }[] = []
  const analysis = analysisQuery.data
  if (analysis) {
    const topWeight = analysis.concentration.top_n_weight_pct
    if (topWeight !== null && topWeight >= CONCENTRATION_FLAG_THRESHOLD_PCT) {
      riskFlags.push({ code: 'concentration', params: { pct: topWeight.toFixed(0) } })
    }
    const elevatedVolatility = analysis.positions.some(
      (p) => p.volatility_pct !== null && p.volatility_pct > VOLATILITY_FLAG_THRESHOLD_PCT,
    )
    if (elevatedVolatility) riskFlags.push({ code: 'volatility' })
  }

  const freshnessSet = [...new Set(decisions.map((d) => d.freshness))]

  if (decisions.length === 0 && riskFlags.length === 0) return null

  return (
    <Card className="mb-6">
      <div className="mb-3 flex items-center justify-between">
        <h2 className="text-base font-semibold text-text">{t('home.topDecisionsTitle')}</h2>
        <Link to={`/portfolio/${portfolioId}`}>
          <Button variant="secondary" size="sm">
            {t('home.viewAllDecisions')}
          </Button>
        </Link>
      </div>

      {topDecisions.length === 0 ? (
        <p className="mb-4 text-sm text-text-muted">{t('home.noDecisionsYet')}</p>
      ) : (
        <ul className="mb-4 flex flex-col gap-2">
          {topDecisions.map((decision) => (
            <li
              key={decision.id}
              className="flex items-center justify-between rounded-control bg-bg px-3 py-2 text-sm"
            >
              <span className="text-text">{decision.instrument_name}</span>
              <div className="flex items-center gap-2">
                <Badge variant={ACTION_VARIANT[decision.action] ?? 'neutral'}>
                  {t(`decisions.action_${decision.action}`)}
                </Badge>
                <span className="text-text-faint">
                  {formatNumber(decision.confidence.overall * 100, language, {
                    maximumFractionDigits: 0,
                  })}
                  %
                </span>
              </div>
            </li>
          ))}
        </ul>
      )}

      {riskFlags.length > 0 && (
        <div className="mb-4">
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-faint">
            {t('home.riskFlagsTitle')}
          </p>
          <ul className="flex flex-col gap-1">
            {riskFlags.map((flag) => (
              <li key={flag.code} className="text-sm text-warning">
                {t(`home.riskFlag_${flag.code}`, flag.params)}
              </li>
            ))}
          </ul>
        </div>
      )}

      {freshnessSet.length > 0 && (
        <div>
          <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-faint">
            {t('home.freshnessSummaryTitle')}
          </p>
          <div className="flex flex-wrap gap-2">
            {freshnessSet.map((freshness) => (
              <ProvenanceBadge key={freshness} freshness={freshness} />
            ))}
          </div>
        </div>
      )}
    </Card>
  )
}

function PortfolioDashboardSection() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const portfoliosQuery = usePortfoliosQuery()
  const firstPortfolio = portfoliosQuery.data?.items[0] ?? null
  const dashboardQuery = useDashboardQuery(firstPortfolio?.id ?? -1)

  if (portfoliosQuery.isLoading) {
    return (
      <Card className="mb-6">
        <Skeleton className="h-24 w-full" />
      </Card>
    )
  }

  if (!firstPortfolio) {
    return (
      <Card className="mb-6">
        <h2 className="mb-1 text-base font-semibold text-text">{t('home.dashboardTitle')}</h2>
        <p className="mb-4 text-sm text-text-muted">{t('home.dashboardEmptyBody')}</p>
        <div className="flex flex-wrap gap-3">
          <Link to="/onboarding">
            <Button size="sm">{t('home.startOnboarding')}</Button>
          </Link>
          <Link to="/portfolio">
            <Button variant="secondary" size="sm">
              {t('home.viewPortfolios')}
            </Button>
          </Link>
        </div>
      </Card>
    )
  }

  if (dashboardQuery.isLoading || !dashboardQuery.data) {
    return (
      <Card className="mb-6">
        <Skeleton className="h-24 w-full" />
      </Card>
    )
  }

  const dashboard = dashboardQuery.data

  return (
    <Card className="mb-6">
      <div className="mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-2">
          <h2 className="text-base font-semibold text-text">{dashboard.portfolio_name}</h2>
          {dashboard.is_demo && <Badge variant="accent">{t('badges.demo')}</Badge>}
        </div>
        <Link to={`/portfolio/${dashboard.portfolio_id}`}>
          <Button variant="secondary" size="sm">
            {t('home.viewFullPortfolio')}
          </Button>
        </Link>
      </div>

      {!dashboard.has_data ? (
        <p className="text-sm text-text-muted">{t('home.dashboardEmptyBody')}</p>
      ) : (
        <div className="flex flex-col gap-4">
          <div>
            <p className="text-xs text-text-muted">{t('home.totalValue')}</p>
            {dashboard.total_in_base_currency !== null ? (
              <p className="text-2xl font-semibold text-text">
                {formatCurrency(
                  dashboard.total_in_base_currency,
                  language,
                  dashboard.base_currency,
                )}
              </p>
            ) : (
              <p className="text-sm text-warning">{t('home.mixedCurrencyNote')}</p>
            )}
            <p className="text-xs text-text-faint">
              {t(`provenance.valueBasis_${dashboard.value_basis}`)}
            </p>
            {dashboard.total_unrealized_pnl_by_currency.length > 0 && (
              <p className="mt-1 text-sm text-text-muted">
                {t('provenance.unrealizedPnl')}:{' '}
                {dashboard.total_unrealized_pnl_by_currency.map((pnl, i) => (
                  <span key={pnl.currency}>
                    {i > 0 && ', '}
                    {formatCurrency(pnl.amount, language, pnl.currency)}
                  </span>
                ))}
              </p>
            )}
          </div>

          <div className="grid grid-cols-2 gap-3 text-sm">
            {dashboard.cash_by_currency.map((c) => (
              <div key={c.currency} className="rounded-control bg-bg px-3 py-2">
                <dt className="text-text-muted">
                  {t('home.cash')} ({c.currency})
                </dt>
                <dd className="font-medium text-text">
                  {formatCurrency(c.amount, language, c.currency)}
                </dd>
              </div>
            ))}
            {dashboard.total_invested_by_currency.map((c) => (
              <div key={c.currency} className="rounded-control bg-bg px-3 py-2">
                <dt className="text-text-muted">
                  {t('home.invested')} ({c.currency})
                </dt>
                <dd className="font-medium text-text">
                  {formatCurrency(c.amount, language, c.currency)}
                </dd>
              </div>
            ))}
          </div>

          {dashboard.goal_progress.length > 0 && (
            <div>
              <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-faint">
                {t('home.goalProgress')}
              </p>
              <div className="flex flex-col gap-2">
                {dashboard.goal_progress.map((goal) => (
                  <div key={goal.goal_id}>
                    <div className="mb-1 flex items-center justify-between text-xs text-text-muted">
                      <span>{goal.name}</span>
                      <span>{goal.pct.toFixed(0)}%</span>
                    </div>
                    <div className="h-2 w-full overflow-hidden rounded-full bg-surface-hover">
                      <div
                        className="h-full bg-accent"
                        style={{ width: `${Math.min(100, goal.pct)}%` }}
                      />
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div>
            <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-text-faint">
              {t('home.recentActivity')}
            </p>
            {dashboard.recent_transactions.length === 0 ? (
              <p className="text-sm text-text-muted">{t('home.noRecentActivity')}</p>
            ) : (
              <ul className="flex flex-col gap-1 text-sm">
                {dashboard.recent_transactions.slice(0, 5).map((txn) => (
                  <li key={txn.id} className="flex items-center justify-between">
                    <span className="text-text-muted">
                      {formatDate(txn.transacted_at, language, { dateStyle: 'medium' })} —{' '}
                      {txn.instrument_name ?? txn.type}
                    </span>
                    <span className="font-medium text-text">
                      {formatCurrency(txn.amount, language, txn.currency)}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </Card>
  )
}

export function HomePage() {
  const { t, i18n } = useTranslation()
  const health = useHealthQuery()
  const language = i18n.language as Language

  return (
    <>
      <PageHeader title={t('home.welcomeTitle')} description={t('app.tagline')} />

      <PortfolioDashboardSection />

      <HomeDecisionsSummary />

      <Card className="mb-6">
        <div className="mb-4 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-semibold text-text">{t('home.statusTitle')}</h2>
            <p className="text-sm text-text-muted">{t('home.statusDescription')}</p>
          </div>
          {health.data && (
            <Badge variant={statusBadgeVariant(health.data.status)}>
              {health.data.status === 'ok' ? t('home.statusOk') : t('home.statusDegraded')}
            </Badge>
          )}
        </div>

        {health.isLoading && (
          <div className="flex flex-col gap-2" data-testid="home-status-loading">
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
          </div>
        )}

        {health.isError && (
          <ErrorState
            title={t('home.loadError')}
            action={
              <Button variant="secondary" size="sm" onClick={() => void health.refetch()}>
                {t('home.retry')}
              </Button>
            }
          />
        )}

        {health.data && (
          <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('home.backend')}</dt>
              <dd className="font-medium text-text">{health.data.backend.status}</dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('home.database')}</dt>
              <dd className="font-medium text-text">{health.data.database.status}</dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('home.migrations')}</dt>
              <dd className="font-medium text-text">
                {health.data.database.up_to_date ? t('home.upToDate') : t('home.outOfDate')}
              </dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('home.appVersion')}</dt>
              <dd className="font-medium text-text">{health.data.app_version}</dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2 sm:col-span-2">
              <dt className="text-text-muted">{t('home.lastChecked')}</dt>
              <dd className="font-medium text-text">
                {formatDate(health.data.generated_at, language)}
              </dd>
            </div>
          </dl>
        )}
      </Card>
    </>
  )
}
