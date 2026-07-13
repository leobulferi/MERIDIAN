import type { Decision, DecisionAction, EvidenceItem, Language } from '@meridian/shared/types'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { ProvenanceBadge } from '../../components/ProvenanceBadge'
import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { EmptyState } from '../../components/ui/EmptyState'
import { ErrorState } from '../../components/ui/ErrorState'
import { Skeleton } from '../../components/ui/Skeleton'
import { formatDate, formatNumber } from '../../lib/format'
import {
  useAnalyzePortfolioMutation,
  useDecisionsQuery,
  useDismissDecisionMutation,
  useSnoozeDecisionMutation,
} from '../../lib/queries'

const ACTION_VARIANT: Record<DecisionAction, 'success' | 'warning' | 'danger' | 'neutral'> = {
  buy: 'success',
  buy_gradually: 'success',
  hold: 'neutral',
  reduce: 'warning',
  sell: 'danger',
  avoid: 'danger',
  wait: 'neutral',
}

function confidenceWord(overall: number): 'low' | 'medium' | 'high' {
  if (overall >= 0.65) return 'high'
  if (overall >= 0.35) return 'medium'
  return 'low'
}

function EvidenceList({ items }: { items: EvidenceItem[] }) {
  const { t } = useTranslation()
  if (items.length === 0) return <p className="text-sm text-text-faint">—</p>
  return (
    <ul className="flex flex-col gap-1 text-sm text-text-muted">
      {items.map((item, i) => (
        <li key={i}>• {t(`decisions.evidence_${item.code}`, item.params)}</li>
      ))}
    </ul>
  )
}

function DecisionCard({ decision, portfolioId }: { decision: Decision; portfolioId: number }) {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const [expanded, setExpanded] = useState(false)
  const dismissMutation = useDismissDecisionMutation(portfolioId)
  const snoozeMutation = useSnoozeDecisionMutation(portfolioId)

  const principalReason =
    decision.supporting_evidence[0] ?? decision.assumptions[0] ?? decision.major_risks[0]

  function handleDismiss() {
    if (!window.confirm(t('decisions.dismissConfirm'))) return
    dismissMutation.mutate(decision.id)
  }

  function handleSnooze(days: number) {
    const until = new Date(Date.now() + days * 24 * 60 * 60 * 1000).toISOString().slice(0, 10)
    snoozeMutation.mutate({ decisionId: decision.id, until })
  }

  return (
    <Card className="mb-4">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-center gap-2">
          <h3 className="text-base font-semibold text-text">{decision.instrument_name}</h3>
          <Badge variant={ACTION_VARIANT[decision.action]}>
            {t(`decisions.action_${decision.action}`)}
          </Badge>
          {decision.is_demo && <Badge variant="accent">{t('badges.demo')}</Badge>}
        </div>
        <ProvenanceBadge freshness={decision.freshness} />
      </div>

      {/* In brief */}
      <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-text-faint">
        {t('decisions.inBrief')}
      </p>
      <div className="mb-3 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        <div>
          <dt className="text-text-muted">{t('decisions.confidenceLabel')}</dt>
          <dd className="font-medium text-text">
            {t(`decisions.confidence_${confidenceWord(decision.confidence.overall)}`)} (
            {formatNumber(decision.confidence.overall * 100, language, {
              maximumFractionDigits: 0,
            })}
            %)
          </dd>
        </div>
        <div>
          <dt className="text-text-muted">{t('decisions.horizonLabel')}</dt>
          <dd className="font-medium text-text">{t(`decisions.horizon_${decision.horizon}`)}</dd>
        </div>
        <div>
          <dt className="text-text-muted">{t('decisions.reviewDateLabel')}</dt>
          <dd className="font-medium text-text">
            {formatDate(decision.review_date, language, { dateStyle: 'medium' })}
          </dd>
        </div>
        <div>
          <dt className="text-text-muted">{t('decisions.indicativeAmountLabel')}</dt>
          <dd className="font-medium text-text">
            {decision.indicative_amount !== null ? (
              `${formatNumber(decision.indicative_amount, language, { maximumFractionDigits: 0 })} ${decision.indicative_amount_currency ?? ''}`
            ) : (
              <span
                className="text-text-faint"
                title={
                  decision.indicative_amount_not_computable_reason
                    ? t(
                        `decisions.indicativeAmountNotComputable_${decision.indicative_amount_not_computable_reason}`,
                      )
                    : undefined
                }
              >
                {t('provenance.notComputable')}
              </span>
            )}
          </dd>
        </div>
      </div>

      {/* Why */}
      {principalReason && (
        <p className="mb-3 text-sm text-text-muted">
          <span className="font-semibold text-text">{t('decisions.why')}:</span>{' '}
          {t(`decisions.evidence_${principalReason.code}`, principalReason.params)}
        </p>
      )}

      {decision.is_demo && (
        <p className="mb-3 text-xs text-warning">{t('decisions.demoWatermark')}</p>
      )}

      <div className="flex flex-wrap items-center gap-2">
        <Button variant="secondary" size="sm" onClick={() => setExpanded((v) => !v)}>
          {expanded ? t('decisions.hideFullAnalysis') : t('decisions.showFullAnalysis')}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={handleDismiss}
          disabled={dismissMutation.isPending}
        >
          {t('decisions.dismiss')}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => handleSnooze(7)}
          disabled={snoozeMutation.isPending}
        >
          {t('decisions.snooze7')}
        </Button>
        <Button
          variant="secondary"
          size="sm"
          onClick={() => handleSnooze(30)}
          disabled={snoozeMutation.isPending}
        >
          {t('decisions.snooze30')}
        </Button>
      </div>

      {/* Full analysis */}
      {expanded && (
        <div className="mt-4 flex flex-col gap-4 border-t border-border pt-4">
          <div className="grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
            <div>
              <dt className="text-text-muted">{t('decisions.currentWeightLabel')}</dt>
              <dd className="font-medium text-text">
                {decision.current_weight_pct !== null
                  ? `${formatNumber(decision.current_weight_pct, language, { maximumFractionDigits: 1 })}%`
                  : '—'}
              </dd>
            </div>
            <div>
              <dt className="text-text-muted">{t('decisions.targetWeightLabel')}</dt>
              <dd className="font-medium text-text">
                {decision.target_weight_pct !== null
                  ? `${formatNumber(decision.target_weight_pct, language, { maximumFractionDigits: 1 })}%`
                  : '—'}
              </dd>
            </div>
            <div>
              <dt className="text-text-muted">{t('decisions.entryRangeLabel')}</dt>
              <dd className="font-medium text-text">
                {decision.entry_price_low !== null && decision.entry_price_high !== null
                  ? `${formatNumber(decision.entry_price_low, language, { maximumFractionDigits: 2 })} – ${formatNumber(decision.entry_price_high, language, { maximumFractionDigits: 2 })}`
                  : '—'}
              </dd>
            </div>
            <div>
              <dt className="text-text-muted">{t('decisions.combinedScoreLabel')}</dt>
              <dd className="font-medium text-text">
                {formatNumber(decision.combined_score, language, { maximumFractionDigits: 2 })}
              </dd>
            </div>
          </div>

          <div>
            <p className="mb-1 text-sm font-semibold text-text">
              {t('decisions.supportingEvidence')}
            </p>
            <EvidenceList items={decision.supporting_evidence} />
          </div>
          <div>
            <p className="mb-1 text-sm font-semibold text-text">
              {t('decisions.contraryEvidence')}
            </p>
            <EvidenceList items={decision.contrary_evidence} />
          </div>
          <div>
            <p className="mb-1 text-sm font-semibold text-text">{t('decisions.majorRisks')}</p>
            <EvidenceList items={decision.major_risks} />
          </div>
          <div>
            <p className="mb-1 text-sm font-semibold text-text">
              {t('decisions.invalidationConditions')}
            </p>
            <EvidenceList items={decision.invalidation_conditions} />
          </div>
          <div>
            <p className="mb-1 text-sm font-semibold text-text">{t('decisions.assumptions')}</p>
            <EvidenceList items={decision.assumptions} />
          </div>
          <p className="text-xs text-text-faint">
            {t('decisions.modelVersionLabel')}: {decision.model_version} ·{' '}
            {t('decisions.generatedAt')} {formatDate(decision.created_at, language)}
          </p>
        </div>
      )}
    </Card>
  )
}

export function DecisionsSection({ portfolioId }: { portfolioId: number }) {
  const { t } = useTranslation()
  const decisionsQuery = useDecisionsQuery(portfolioId)
  const analyzeMutation = useAnalyzePortfolioMutation(portfolioId)

  const decisions = decisionsQuery.data ?? []
  const unsupported = analyzeMutation.data?.unsupported ?? []

  return (
    <Card className="mb-6">
      <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-text">{t('decisions.title')}</h2>
          <p className="text-sm text-text-muted">{t('decisions.description')}</p>
        </div>
        <Button
          onClick={() => analyzeMutation.mutate()}
          disabled={analyzeMutation.isPending}
          size="sm"
        >
          {analyzeMutation.isPending ? t('decisions.analyzing') : t('decisions.analyzeButton')}
        </Button>
      </div>
      <p className="mb-4 text-xs text-text-faint">{t('decisions.analyzeHint')}</p>

      {decisionsQuery.isLoading && <Skeleton className="h-24 w-full" />}
      {decisionsQuery.isError && <ErrorState title={t('settings.loadError')} />}

      {!decisionsQuery.isLoading && decisions.length === 0 && (
        <EmptyState title={t('decisions.emptyTitle')} description={t('decisions.emptyBody')} />
      )}

      {decisions.map((decision) => (
        <DecisionCard key={decision.id} decision={decision} portfolioId={portfolioId} />
      ))}

      {unsupported.length > 0 && (
        <div className="mt-2 rounded-control border border-dashed border-border p-3">
          <p className="mb-1 text-sm font-semibold text-text">
            {t('decisions.unsupportedTitle')} —{' '}
            {t('decisions.unsupportedBody', { count: unsupported.length })}
          </p>
          <ul className="flex flex-col gap-1 text-sm text-text-muted">
            {unsupported.map((u) => (
              <li key={u.instrument_id}>
                {u.instrument_name}: {t(`decisions.reason_${u.reason}`, { defaultValue: u.reason })}
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  )
}
