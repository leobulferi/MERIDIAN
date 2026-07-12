import type { Language, Provenance } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'

import { formatDate, formatNumber } from '../lib/format'
import { ProvenanceBadge } from './ProvenanceBadge'

interface ProvenancePanelProps {
  provenance: Provenance
}

/** Full detail panel: provider, freshness, delay, retrieved-at, quality — CLAUDE.md
 * Phase 3 §10's required "provenance panel". */
export function ProvenancePanel({ provenance }: ProvenancePanelProps) {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language

  return (
    <div className="flex flex-col gap-2 rounded-control bg-bg p-3 text-sm">
      <div className="flex items-center justify-between">
        <span className="text-text-muted">{t('provenance.provider')}</span>
        <span className="font-medium text-text">
          {t(`provenance.provider_${provenance.provider}`, provenance.provider)}
        </span>
      </div>
      <div className="flex items-center justify-between">
        <span className="text-text-muted">{t('provenance.freshness')}</span>
        <ProvenanceBadge freshness={provenance.freshness} />
      </div>
      {provenance.market_timestamp && (
        <div className="flex items-center justify-between">
          <span className="text-text-muted">{t('provenance.marketTimestamp')}</span>
          <span className="text-text">
            {formatDate(provenance.market_timestamp, language, { dateStyle: 'medium' })}
          </span>
        </div>
      )}
      <div className="flex items-center justify-between">
        <span className="text-text-muted">{t('provenance.retrievedAt')}</span>
        <span className="text-text">
          {formatDate(provenance.retrieved_at, language, {
            dateStyle: 'medium',
            timeStyle: 'short',
          })}
        </span>
      </div>
      <div className="flex items-center justify-between">
        <span className="text-text-muted">{t('provenance.qualityScore')}</span>
        <span className="text-text">
          {formatNumber(provenance.quality_score, language, { maximumFractionDigits: 2 })}
        </span>
      </div>
      {provenance.error && (
        <div className="flex items-center justify-between">
          <span className="text-text-muted">{t('provenance.error')}</span>
          <span className="text-danger">{provenance.error}</span>
        </div>
      )}
    </div>
  )
}
