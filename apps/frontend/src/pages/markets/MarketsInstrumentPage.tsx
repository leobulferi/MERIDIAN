import type { Language } from '@meridian/shared/types'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, useParams } from 'react-router-dom'

import { PriceChart } from '../../components/PriceChart'
import { ProvenancePanel } from '../../components/ProvenancePanel'
import { Card } from '../../components/ui/Card'
import { ErrorState } from '../../components/ui/ErrorState'
import { PageHeader } from '../../components/ui/PageHeader'
import { Skeleton } from '../../components/ui/Skeleton'
import { formatNumber } from '../../lib/format'
import { useHistoryQuery, useQuoteQuery } from '../../lib/queries'
import { type TimeframeKey, TIMEFRAMES, daysForTimeframe } from '../../lib/timeframes'

export function MarketsInstrumentPage() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const params = useParams<{ symbol: string }>()
  const symbol = params.symbol ?? ''
  const [timeframe, setTimeframe] = useState<TimeframeKey>('3M')

  const quoteQuery = useQuoteQuery(symbol)
  const historyQuery = useHistoryQuery(symbol, 'USD', daysForTimeframe(timeframe))

  return (
    <>
      <Link to="/markets" className="mb-4 inline-block text-sm text-accent-soft">
        &larr; {t('markets.backToSearch')}
      </Link>

      <PageHeader title={symbol} />

      <Card className="mb-6">
        {quoteQuery.isLoading && <Skeleton className="h-24 w-full" />}
        {quoteQuery.isError && <ErrorState title={t('markets.loadError')} />}
        {quoteQuery.data && (
          <div className="flex flex-col gap-4">
            <div className="flex items-baseline justify-between">
              <div>
                <p className="text-xs text-text-muted">{t('markets.latestQuote')}</p>
                <p className="text-3xl font-semibold text-text" data-testid="quote-price">
                  {formatNumber(quoteQuery.data.price, language, { maximumFractionDigits: 2 })}{' '}
                  {quoteQuery.data.currency}
                </p>
              </div>
              {quoteQuery.data.change_pct !== null && (
                <p className="text-sm text-text-muted">
                  {t('markets.change')}: {quoteQuery.data.change_pct.toFixed(2)}%
                </p>
              )}
            </div>
            {quoteQuery.data.previous_close !== null && (
              <p className="text-sm text-text-muted">
                {t('markets.previousClose')}:{' '}
                {formatNumber(quoteQuery.data.previous_close, language, {
                  maximumFractionDigits: 2,
                })}
              </p>
            )}
            <ProvenancePanel provenance={quoteQuery.data.provenance} />
          </div>
        )}
      </Card>

      <Card>
        <div className="mb-3 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-text">{t('markets.priceHistory')}</h2>
          <div
            className="flex flex-wrap gap-1"
            role="group"
            aria-label={t('markets.timeframeGroupLabel')}
          >
            {TIMEFRAMES.map((tf) => (
              <button
                key={tf}
                type="button"
                onClick={() => setTimeframe(tf)}
                aria-pressed={timeframe === tf}
                className={`rounded-full border px-2.5 py-1 text-xs font-medium transition-colors ${
                  timeframe === tf
                    ? 'border-accent/30 bg-accent/15 text-accent-soft'
                    : 'border-border bg-surface text-text-muted hover:bg-surface-hover'
                }`}
              >
                {t(`markets.timeframe_${tf.toLowerCase()}`)}
              </button>
            ))}
          </div>
        </div>
        {historyQuery.isLoading && <Skeleton className="h-40 w-full" />}
        {historyQuery.isError && <ErrorState title={t('markets.loadError')} />}
        {historyQuery.data && (
          <>
            <PriceChart bars={historyQuery.data.bars} currency={historyQuery.data.currency} />
            <div className="mt-4">
              <ProvenancePanel
                provenance={historyQuery.data.provenance}
                downsampled={historyQuery.data.downsampled}
              />
            </div>
          </>
        )}
      </Card>
    </>
  )
}
