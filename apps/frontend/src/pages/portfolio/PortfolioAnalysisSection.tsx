import type { Language } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'

import { GlossaryTerm } from '../../components/GlossaryTerm'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import { ErrorState } from '../../components/ui/ErrorState'
import { Skeleton } from '../../components/ui/Skeleton'
import { formatNumber } from '../../lib/format'
import { usePortfolioAnalysisQuery } from '../../lib/queries'

function Metric({
  label,
  value,
  termId,
}: {
  label: string
  value: string | null
  termId?: string
}) {
  return (
    <div className="rounded-control bg-bg px-3 py-2">
      <dt className="text-xs text-text-muted">
        {termId ? <GlossaryTerm termId={termId}>{label}</GlossaryTerm> : label}
      </dt>
      <dd className="font-medium text-text">{value ?? '—'}</dd>
    </div>
  )
}

function dataQualityVariant(label: string): 'success' | 'warning' | 'danger' | 'neutral' {
  if (label === 'good') return 'success'
  if (label === 'degraded') return 'warning'
  if (label === 'poor') return 'danger'
  return 'neutral'
}

export function PortfolioAnalysisSection({ portfolioId }: { portfolioId: number }) {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const query = usePortfolioAnalysisQuery(portfolioId)

  if (query.isLoading) {
    return (
      <Card className="mb-6">
        <Skeleton className="h-24 w-full" />
      </Card>
    )
  }
  if (query.isError || !query.data) {
    return (
      <Card className="mb-6">
        <ErrorState title={t('settings.loadError')} />
      </Card>
    )
  }

  const analysis = query.data
  const pct = (v: number | null) =>
    v !== null ? `${formatNumber(v, language, { maximumFractionDigits: 2 })}%` : null
  const num = (v: number | null) =>
    v !== null ? formatNumber(v, language, { maximumFractionDigits: 2 }) : null

  return (
    <Card className="mb-6">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-text">{t('analysis.title')}</h2>
          <p className="text-sm text-text-muted">{t('analysis.description')}</p>
        </div>
        <Badge variant={dataQualityVariant(analysis.data_quality_label)}>
          {t(`analysis.dataQuality_${analysis.data_quality_label}`)}
        </Badge>
      </div>

      {/* Performance since inception */}
      <div className="mb-5">
        <h3 className="mb-2 text-sm font-semibold text-text">{t('analysis.performanceTitle')}</h3>
        {analysis.performance_since_inception.not_computable_reason ? (
          <p className="text-sm text-text-faint">
            {t(
              `analysis.notComputable_${analysis.performance_since_inception.not_computable_reason.split(':')[0]}`,
              { defaultValue: analysis.performance_since_inception.not_computable_reason },
            )}
          </p>
        ) : (
          <p className="text-sm text-text">
            <GlossaryTerm termId="xirr">
              {t(`analysis.performanceMethod_${analysis.performance_since_inception.method}`)}
            </GlossaryTerm>
            : {pct(analysis.performance_since_inception.annualized_return_pct)}
          </p>
        )}
      </div>

      {/* Risk metrics */}
      <div className="mb-5">
        <h3 className="mb-1 text-sm font-semibold text-text">{t('analysis.riskTitle')}</h3>
        <p className="mb-2 text-xs text-text-faint">{t('analysis.riskMethodNote')}</p>
        {analysis.risk.not_computable_reason ? (
          <p className="text-sm text-text-faint">{t('analysis.riskNotComputable')}</p>
        ) : (
          <>
            <p className="mb-2 text-xs text-text-muted">
              {t('analysis.positionsCovered', {
                covered: analysis.risk.positions_covered,
                total: analysis.risk.positions_covered + analysis.risk.positions_excluded,
              })}
            </p>
            <dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
              <Metric
                label={t('analysis.volatility')}
                value={pct(analysis.risk.volatility_pct)}
                termId="volatility"
              />
              <Metric
                label={t('analysis.sharpe')}
                value={num(analysis.risk.sharpe)}
                termId="sharpe_ratio"
              />
              <Metric
                label={t('analysis.sortino')}
                value={num(analysis.risk.sortino)}
                termId="sortino_ratio"
              />
              <Metric
                label={t('analysis.calmar')}
                value={num(analysis.risk.calmar)}
                termId="calmar_ratio"
              />
              <Metric
                label={t('analysis.maxDrawdown')}
                value={pct(analysis.risk.max_drawdown_pct)}
                termId="max_drawdown"
              />
              <Metric
                label={t('analysis.var95')}
                value={pct(analysis.risk.historical_var_95_pct)}
                termId="var"
              />
              <Metric
                label={t('analysis.es95')}
                value={pct(analysis.risk.expected_shortfall_95_pct)}
                termId="expected_shortfall"
              />
            </dl>
          </>
        )}
      </div>

      {/* Concentration */}
      <div className="mb-5">
        <h3 className="mb-2 text-sm font-semibold text-text">{t('analysis.concentrationTitle')}</h3>
        {analysis.concentration.not_computable_reason ? (
          <p className="text-sm text-text-faint">{t('analysis.concentrationNotComputable')}</p>
        ) : (
          <dl className="grid grid-cols-2 gap-2 text-sm sm:grid-cols-3">
            <Metric
              label={t('analysis.topNWeight', { n: analysis.concentration.top_n })}
              value={pct(analysis.concentration.top_n_weight_pct)}
              termId="concentration"
            />
            <Metric
              label={t('analysis.hhi')}
              value={num(analysis.concentration.hhi)}
              termId="concentration"
            />
          </dl>
        )}
      </div>

      {/* Correlation clusters */}
      <div className="mb-5">
        <h3 className="mb-2 text-sm font-semibold text-text">
          <GlossaryTerm termId="correlation">{t('analysis.correlationTitle')}</GlossaryTerm>
        </h3>
        <p className="mb-2 text-xs text-text-faint">{t('analysis.correlationDescription')}</p>
        {analysis.correlation_clusters.length === 0 ? (
          <p className="text-sm text-text-faint">{t('analysis.correlationEmpty')}</p>
        ) : (
          <ul className="flex flex-col gap-1 text-sm text-text">
            {analysis.correlation_clusters.map((cluster, i) => (
              <li key={i}>{cluster.members.join(', ')}</li>
            ))}
          </ul>
        )}
      </div>

      {/* Goal distance */}
      {analysis.goal_distance.length > 0 && (
        <div className="mb-5">
          <h3 className="mb-2 text-sm font-semibold text-text">
            {t('analysis.goalDistanceTitle')}
          </h3>
          {analysis.goal_distance.map((goal) => (
            <div key={goal.goal_id} className="mb-2 rounded-control bg-bg px-3 py-2 text-sm">
              <div className="mb-1 flex items-center justify-between">
                <span className="font-medium text-text">{goal.name}</span>
                {goal.status && (
                  <Badge
                    variant={
                      goal.status === 'ahead'
                        ? 'success'
                        : goal.status === 'behind'
                          ? 'warning'
                          : 'neutral'
                    }
                  >
                    {t(`analysis.status_${goal.status}`)}
                  </Badge>
                )}
              </div>
              {goal.not_computable_reason ? (
                <p className="text-text-faint">
                  {t(`analysis.goalNotComputable_${goal.not_computable_reason}`, {
                    defaultValue: goal.not_computable_reason,
                  })}
                </p>
              ) : (
                <p className="text-text-muted">
                  {t('analysis.projectedValue')}: {num(goal.projected_value)} —{' '}
                  {t('analysis.goalDistanceAssumption', { rate: goal.assumed_annual_return_pct })}
                </p>
              )}
            </div>
          ))}
        </div>
      )}

      {/* Not computable summary */}
      {analysis.not_computable.length > 0 && (
        <div>
          <h3 className="mb-1 text-sm font-semibold text-text">
            {t('analysis.notComputableListTitle')}
          </h3>
          <ul className="flex flex-col gap-1 text-sm text-text-faint">
            {analysis.not_computable.map((item, i) => (
              <li key={i}>
                {item.metric}: {item.reason}
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  )
}
