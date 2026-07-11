import type { Language } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'

import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { PageHeader } from '../components/ui/PageHeader'
import { Skeleton } from '../components/ui/Skeleton'
import { formatDate } from '../lib/format'
import { useHealthQuery } from '../lib/queries'

function statusBadgeVariant(status: 'ok' | 'degraded'): 'success' | 'warning' {
  return status === 'ok' ? 'success' : 'warning'
}

export function HomePage() {
  const { t, i18n } = useTranslation()
  const health = useHealthQuery()
  const language = i18n.language as Language

  return (
    <>
      <PageHeader title={t('home.welcomeTitle')} description={t('app.tagline')} />

      <Card className="mb-6">
        <p className="text-sm text-text-muted">{t('home.welcomeBody')}</p>
      </Card>

      <Card>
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
