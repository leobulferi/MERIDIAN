import type { Language } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'

import { formatPercent } from '../lib/format'
import { useTopGainersQuery } from '../lib/queries'
import { ProvenanceBadge } from './ProvenanceBadge'
import { Card } from './ui/Card'
import { ErrorState } from './ui/ErrorState'
import { Skeleton } from './ui/Skeleton'

/** "Top of the week": top 10 by % change over the trailing 5 trading days, from a small
 * documented universe (tracked instruments + a curated liquid US+IT fixture list — see
 * `market_data_service.CURATED_GAINERS_UNIVERSE`), never implied to be the whole market.
 */
export function TopGainersCard() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const gainersQuery = useTopGainersQuery()

  return (
    <Card className="mb-6">
      <h2 className="text-base font-semibold text-text">{t('markets.topGainersTitle')}</h2>
      <p className="mb-3 text-sm text-text-muted">{t('markets.topGainersDescription')}</p>

      {gainersQuery.isLoading && (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
          <Skeleton className="h-10 w-full" />
        </div>
      )}

      {gainersQuery.isError && <ErrorState title={t('markets.topGainersLoadError')} />}

      {gainersQuery.data && gainersQuery.data.items.length === 0 && (
        <p className="text-sm text-text-muted">{t('markets.topGainersEmpty')}</p>
      )}

      {gainersQuery.data && gainersQuery.data.items.length > 0 && (
        <>
          <div className="overflow-x-auto">
            <table className="w-full whitespace-nowrap text-left text-sm">
              <thead>
                <tr className="text-text-muted">
                  <th className="py-1 pr-3">#</th>
                  <th className="py-1 pr-3">{t('portfolio.instrumentName')}</th>
                  <th className="py-1 pr-3">{t('markets.change')}</th>
                  <th className="py-1">{t('provenance.freshness')}</th>
                </tr>
              </thead>
              <tbody>
                {gainersQuery.data.items.map((gainer, index) => (
                  <tr key={gainer.symbol} className="border-t border-border">
                    <td className="py-1.5 pr-3 text-text-muted">{index + 1}</td>
                    <td className="py-1.5 pr-3">
                      <Link
                        to={`/markets/${gainer.symbol}`}
                        className="font-medium text-text hover:text-accent-soft"
                      >
                        {gainer.symbol}
                      </Link>{' '}
                      <span className="text-text-muted">{gainer.name}</span>
                      {gainer.exchange && (
                        <span className="ml-1 text-xs text-text-faint">({gainer.exchange})</span>
                      )}
                    </td>
                    <td
                      className={`py-1.5 pr-3 font-medium ${
                        gainer.change_pct >= 0 ? 'text-success' : 'text-danger'
                      }`}
                    >
                      {formatPercent(gainer.change_pct / 100, language, {
                        signDisplay: 'always',
                        maximumFractionDigits: 2,
                      })}
                    </td>
                    <td className="py-1.5">
                      <ProvenanceBadge freshness={gainer.provenance.freshness} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-text-faint">
            {t('markets.topGainersUniverseNote', { count: gainersQuery.data.universe_size })}
          </p>
        </>
      )}
    </Card>
  )
}
