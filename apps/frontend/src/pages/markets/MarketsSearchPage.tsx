import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'

import { TopGainersCard } from '../../components/TopGainersCard'
import { Badge } from '../../components/ui/Badge'
import { Card } from '../../components/ui/Card'
import { EmptyState } from '../../components/ui/EmptyState'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { Skeleton } from '../../components/ui/Skeleton'
import { useSearchMarketInstruments } from '../../lib/queries'

export function MarketsSearchPage() {
  const { t } = useTranslation()
  const [query, setQuery] = useState('')
  const searchQuery = useSearchMarketInstruments(query)

  return (
    <>
      <PageHeader title={t('markets.title')} description={t('markets.description')} />

      <TopGainersCard />

      <Card className="mb-6">
        <Input
          label={t('markets.title')}
          placeholder={t('markets.searchPlaceholder')}
          hint={t('markets.searchHint')}
          value={query}
          onChange={(e) => setQuery(e.target.value)}
        />
      </Card>

      {searchQuery.isLoading && (
        <div className="flex flex-col gap-2">
          <Skeleton className="h-14 w-full" />
          <Skeleton className="h-14 w-full" />
        </div>
      )}

      {searchQuery.data && searchQuery.data.length === 0 && query.trim() && (
        <EmptyState title={t('markets.searchEmpty')} />
      )}

      {searchQuery.data && searchQuery.data.length > 0 && (
        <div className="flex flex-col gap-2">
          {searchQuery.data.map((result) => (
            <Link key={result.symbol} to={`/markets/${result.symbol}`}>
              <Card className="flex items-center justify-between gap-3 hover:bg-surface-hover">
                <div>
                  <p className="font-medium text-text">
                    {result.symbol} — {result.name}
                  </p>
                  <p className="text-sm text-text-muted">
                    {result.asset_class} · {result.currency}
                    {result.exchange && <> · {result.exchange}</>}
                  </p>
                </div>
                {result.provenance.freshness === 'demo' && (
                  <Badge variant="accent">{t('badges.demo')}</Badge>
                )}
              </Card>
            </Link>
          ))}
        </div>
      )}
    </>
  )
}
