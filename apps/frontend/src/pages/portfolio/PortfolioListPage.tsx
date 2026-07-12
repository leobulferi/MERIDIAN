import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link } from 'react-router-dom'

import { Badge } from '../../components/ui/Badge'
import { Button } from '../../components/ui/Button'
import { Card } from '../../components/ui/Card'
import { EmptyState } from '../../components/ui/EmptyState'
import { ErrorState } from '../../components/ui/ErrorState'
import { Input } from '../../components/ui/Input'
import { PageHeader } from '../../components/ui/PageHeader'
import { Skeleton } from '../../components/ui/Skeleton'
import {
  useCreatePortfolioMutation,
  usePortfoliosQuery,
  useResetDemoMutation,
} from '../../lib/queries'

export function PortfolioListPage() {
  const { t } = useTranslation()
  const portfoliosQuery = usePortfoliosQuery()
  const createMutation = useCreatePortfolioMutation()
  const resetDemoMutation = useResetDemoMutation()
  const [name, setName] = useState('')

  function handleCreate() {
    if (!name.trim()) return
    createMutation.mutate({ name: name.trim() }, { onSuccess: () => setName('') })
  }

  return (
    <>
      <PageHeader title={t('portfolio.listTitle')} description={t('portfolio.listDescription')} />

      <Card className="mb-6">
        <h2 className="mb-3 text-base font-semibold text-text">{t('portfolio.createTitle')}</h2>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
          <div className="flex-1">
            <Input
              label={t('portfolio.createTitle')}
              placeholder={t('portfolio.namePlaceholder')}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <Button onClick={handleCreate} disabled={createMutation.isPending || !name.trim()}>
            {t('portfolio.createAction')}
          </Button>
        </div>
      </Card>

      {portfoliosQuery.isLoading && (
        <div className="flex flex-col gap-3">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      )}

      {portfoliosQuery.isError && <ErrorState title={t('settings.loadError')} />}

      {portfoliosQuery.data && portfoliosQuery.data.items.length === 0 && (
        <EmptyState
          title={t('portfolio.emptyTitle')}
          description={t('portfolio.emptyBody')}
          action={
            <Button
              variant="secondary"
              onClick={() => resetDemoMutation.mutate()}
              disabled={resetDemoMutation.isPending}
            >
              {t('portfolio.createDemoAction')}
            </Button>
          }
        />
      )}

      {portfoliosQuery.data && portfoliosQuery.data.items.length > 0 && (
        <div className="flex flex-col gap-3">
          {portfoliosQuery.data.items.map((portfolio) => (
            <Card key={portfolio.id} className="flex items-center justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <p className="font-medium text-text">{portfolio.name}</p>
                  {portfolio.is_demo && <Badge variant="accent">{t('badges.demo')}</Badge>}
                </div>
                <p className="text-sm text-text-muted">{portfolio.base_currency}</p>
              </div>
              <Link to={`/portfolio/${portfolio.id}`}>
                <Button variant="secondary" size="sm">
                  {t('portfolio.openAction')}
                </Button>
              </Link>
            </Card>
          ))}
        </div>
      )}
    </>
  )
}
