import type { Language } from '@meridian/shared/types'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { Input } from '../components/ui/Input'
import { Skeleton } from '../components/ui/Skeleton'
import { formatDate } from '../lib/format'
import {
  useCacheStatsQuery,
  useClearCacheMutation,
  useProvidersQuery,
  useTestProviderConnectionMutation,
  useUpdateProviderConfigurationMutation,
} from '../lib/queries'

function statusBadgeVariant(status: string): 'success' | 'warning' | 'danger' | 'neutral' {
  if (status === 'ok') return 'success'
  if (status === 'degraded') return 'warning'
  if (status === 'error') return 'danger'
  return 'neutral'
}

export function ProvidersSection() {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const providersQuery = useProvidersQuery()
  const cacheStatsQuery = useCacheStatsQuery()
  const updateConfigMutation = useUpdateProviderConfigurationMutation()
  const testConnectionMutation = useTestProviderConnectionMutation()
  const clearCacheMutation = useClearCacheMutation()

  const [apiKey, setApiKey] = useState('')

  const alphaVantage = providersQuery.data?.find((p) => p.provider_name === 'alpha_vantage')
  const demo = providersQuery.data?.find((p) => p.provider_name === 'demo')

  function handleSaveKey() {
    if (!apiKey.trim()) return
    updateConfigMutation.mutate({
      providerName: 'alpha_vantage',
      payload: { api_key: apiKey.trim(), enabled: true },
    })
  }

  function handleToggleEnabled(enabled: boolean) {
    updateConfigMutation.mutate({ providerName: 'alpha_vantage', payload: { enabled } })
  }

  function handleClearCache() {
    if (!window.confirm(t('settings.clearCacheConfirm'))) return
    clearCacheMutation.mutate()
  }

  return (
    <Card className="mt-6">
      <h2 className="mb-1 text-base font-semibold text-text">{t('settings.providersTitle')}</h2>
      <p className="mb-4 text-sm text-text-muted">{t('settings.providersDescription')}</p>

      {providersQuery.isLoading && <Skeleton className="h-24 w-full" />}
      {providersQuery.isError && <ErrorState title={t('markets.loadError')} />}

      {demo && (
        <div className="mb-4 flex items-center justify-between rounded-control bg-bg px-3 py-2">
          <span className="font-medium text-text">{t('settings.provider_demo')}</span>
          <Badge variant={statusBadgeVariant(demo.status)}>
            {t(`settings.status_${demo.status}`)}
          </Badge>
        </div>
      )}

      {alphaVantage && (
        <div className="flex flex-col gap-3 rounded-control border border-border p-3">
          <div className="flex items-center justify-between">
            <span className="font-medium text-text">{t('settings.provider_alpha_vantage')}</span>
            <Badge variant={statusBadgeVariant(alphaVantage.status)}>
              {t(`settings.status_${alphaVantage.status}`)}
            </Badge>
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
            <div className="flex-1">
              <Input
                label={t('settings.apiKeyLabel')}
                hint={t('settings.apiKeyHint')}
                type="password"
                placeholder={t('settings.apiKeyPlaceholder')}
                value={apiKey}
                onChange={(e) => setApiKey(e.target.value)}
              />
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={handleSaveKey}
              disabled={updateConfigMutation.isPending || !apiKey.trim()}
            >
              {t('settings.saveKey')}
            </Button>
          </div>

          <label className="flex items-center gap-3">
            <input
              type="checkbox"
              className="h-5 w-5 accent-accent"
              checked={alphaVantage.enabled}
              onChange={(e) => handleToggleEnabled(e.target.checked)}
            />
            <span className="text-sm font-medium text-text">{t('settings.enableProvider')}</span>
          </label>

          <dl className="grid grid-cols-2 gap-2 text-sm">
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.requestsToday')}</dt>
              <dd className="font-medium text-text">
                {alphaVantage.requests_today}
                {alphaVantage.daily_quota !== null ? ` / ${alphaVantage.daily_quota}` : ''}
              </dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.quotaResetAt')}</dt>
              <dd className="font-medium text-text">
                {alphaVantage.quota_reset_at
                  ? formatDate(alphaVantage.quota_reset_at, language, { timeStyle: 'short' })
                  : t('settings.never')}
              </dd>
            </div>
            <div className="col-span-2 flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.lastSuccess')}</dt>
              <dd className="font-medium text-text">
                {alphaVantage.last_success_at
                  ? formatDate(alphaVantage.last_success_at, language, {
                      dateStyle: 'medium',
                      timeStyle: 'short',
                    })
                  : t('settings.never')}
              </dd>
            </div>
            {alphaVantage.last_error_message && (
              <div className="col-span-2 rounded-control border border-danger/30 bg-danger/5 px-3 py-2">
                <dt className="text-xs text-text-muted">{t('settings.lastError')}</dt>
                <dd className="text-danger">{alphaVantage.last_error_message}</dd>
              </div>
            )}
          </dl>

          <div className="flex items-center gap-3">
            <Button
              variant="secondary"
              size="sm"
              onClick={() => testConnectionMutation.mutate('alpha_vantage')}
              disabled={testConnectionMutation.isPending || !alphaVantage.has_api_key}
            >
              {t('settings.testConnection')}
            </Button>
            {testConnectionMutation.data && (
              <Badge variant={testConnectionMutation.data.ok ? 'success' : 'danger'}>
                {testConnectionMutation.data.ok
                  ? t('settings.testSuccess')
                  : t('settings.testFailure', { message: testConnectionMutation.data.message })}
              </Badge>
            )}
          </div>
        </div>
      )}

      <div className="mt-4 border-t border-border pt-4">
        <h3 className="mb-1 text-sm font-semibold text-text">{t('settings.cacheStatsTitle')}</h3>
        <p className="mb-3 text-sm text-text-muted">{t('settings.cacheStatsDescription')}</p>
        {cacheStatsQuery.data && (
          <dl className="mb-3 grid grid-cols-1 gap-2 text-sm sm:grid-cols-3">
            <div className="rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.cachePoints')}</dt>
              <dd className="font-medium text-text">{cacheStatsQuery.data.total_points}</dd>
            </div>
            <div className="rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.cacheOldest')}</dt>
              <dd className="font-medium text-text">
                {cacheStatsQuery.data.oldest_retrieved_at
                  ? formatDate(cacheStatsQuery.data.oldest_retrieved_at, language, {
                      dateStyle: 'medium',
                    })
                  : '—'}
              </dd>
            </div>
            <div className="rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.cacheNewest')}</dt>
              <dd className="font-medium text-text">
                {cacheStatsQuery.data.newest_retrieved_at
                  ? formatDate(cacheStatsQuery.data.newest_retrieved_at, language, {
                      dateStyle: 'medium',
                    })
                  : '—'}
              </dd>
            </div>
          </dl>
        )}
        <div className="flex items-center gap-3">
          <Button
            variant="secondary"
            size="sm"
            onClick={handleClearCache}
            disabled={clearCacheMutation.isPending}
          >
            {t('settings.clearCacheAction')}
          </Button>
          {clearCacheMutation.isSuccess && (
            <Badge variant="success">
              {t('settings.clearCacheSuccess', { count: clearCacheMutation.data.cleared })}
            </Badge>
          )}
        </div>
      </div>
    </Card>
  )
}
