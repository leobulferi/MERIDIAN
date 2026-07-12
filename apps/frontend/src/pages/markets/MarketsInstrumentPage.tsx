import type { Language } from '@meridian/shared/types'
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

export function MarketsInstrumentPage() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const params = useParams<{ symbol: string }>()
  const symbol = params.symbol ?? ''

  const quoteQuery = useQuoteQuery(symbol)
  const historyQuery = useHistoryQuery(symbol, 'USD', 90)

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
        <h2 className="mb-3 text-base font-semibold text-text">
          {t('markets.priceHistory', { days: 90 })}
        </h2>
        {historyQuery.isLoading && <Skeleton className="h-40 w-full" />}
        {historyQuery.isError && <ErrorState title={t('markets.loadError')} />}
        {historyQuery.data && (
          <>
            <PriceChart bars={historyQuery.data.bars} currency={historyQuery.data.currency} />
            <div className="mt-4">
              <ProvenancePanel provenance={historyQuery.data.provenance} />
            </div>
          </>
        )}
      </Card>
    </>
  )
}
