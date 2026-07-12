import type { AllowedCurrency, Language } from '@meridian/shared/types'
import { ALLOWED_CURRENCIES } from '@meridian/shared/types'
import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { PageHeader } from '../components/ui/PageHeader'
import { Select } from '../components/ui/Select'
import { Skeleton } from '../components/ui/Skeleton'
import { Tooltip } from '../components/ui/Tooltip'
import {
  useDiagnosticsQuery,
  useResetDemoMutation,
  useSettingsQuery,
  useUpdateSettingsMutation,
} from '../lib/queries'
import { ProvidersSection } from './ProvidersSection'

interface FormState {
  language: Language
  base_currency: AllowedCurrency
  low_resource_mode: boolean
  demo_mode: boolean
}

export function SettingsPage() {
  const { t, i18n } = useTranslation()
  const settingsQuery = useSettingsQuery()
  const diagnosticsQuery = useDiagnosticsQuery(true)
  const updateMutation = useUpdateSettingsMutation()
  const resetDemoMutation = useResetDemoMutation()

  const [form, setForm] = useState<FormState | null>(null)

  useEffect(() => {
    if (settingsQuery.data) {
      setForm({
        language: settingsQuery.data.language,
        base_currency: settingsQuery.data.base_currency as AllowedCurrency,
        low_resource_mode: settingsQuery.data.low_resource_mode,
        demo_mode: settingsQuery.data.demo_mode,
      })
    }
  }, [settingsQuery.data])

  function handleLanguageChange(language: Language) {
    setForm((current) => (current ? { ...current, language } : current))
    void i18n.changeLanguage(language)
    // Unlike the other fields (batched behind "Save"), language is a switcher:
    // it takes effect and persists immediately, so a reload never shows the UI in
    // one language while the dropdown displays another (unsaved) one.
    updateMutation.mutate({ language })
  }

  function handleSave() {
    if (!form) return
    updateMutation.mutate(form)
  }

  return (
    <>
      <PageHeader title={t('settings.title')} description={t('settings.description')} />

      <Card className="mb-6">
        {settingsQuery.isLoading && (
          <div className="flex flex-col gap-3">
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
            <Skeleton className="h-10 w-full" />
          </div>
        )}

        {settingsQuery.isError && <ErrorState title={t('settings.loadError')} />}

        {form && (
          <div className="flex flex-col gap-5">
            <Select
              label={t('settings.language')}
              hint={t('settings.languageHint')}
              value={form.language}
              onChange={(event) => handleLanguageChange(event.target.value as Language)}
            >
              <option value="it">{t('settings.languageIt')}</option>
              <option value="en">{t('settings.languageEn')}</option>
            </Select>

            <Select
              label={t('settings.baseCurrency')}
              hint={t('settings.baseCurrencyHint')}
              value={form.base_currency}
              onChange={(event) =>
                setForm((current) =>
                  current
                    ? { ...current, base_currency: event.target.value as AllowedCurrency }
                    : current,
                )
              }
            >
              {ALLOWED_CURRENCIES.map((currency) => (
                <option key={currency} value={currency}>
                  {currency}
                </option>
              ))}
            </Select>

            <div>
              <p className="text-sm font-medium text-text">{t('settings.theme')}</p>
              <p className="mt-1 text-sm text-text-muted">{t('settings.themeNote')}</p>
            </div>

            <label className="flex items-start justify-between gap-4">
              <span>
                <Tooltip content={t('settings.lowResourceModeTooltip')}>
                  <span className="cursor-help text-sm font-medium text-text underline decoration-dotted underline-offset-2">
                    {t('settings.lowResourceMode')}
                  </span>
                </Tooltip>
                <span className="block text-sm text-text-muted">
                  {t('settings.lowResourceModeHint')}
                </span>
              </span>
              <input
                type="checkbox"
                className="mt-1 h-5 w-5 shrink-0 accent-accent"
                checked={form.low_resource_mode}
                onChange={(event) =>
                  setForm((current) =>
                    current ? { ...current, low_resource_mode: event.target.checked } : current,
                  )
                }
              />
            </label>

            <label className="flex items-start justify-between gap-4">
              <span>
                <span className="block text-sm font-medium text-text">
                  {t('settings.demoMode')}
                </span>
                <span className="block text-sm text-text-muted">{t('settings.demoModeHint')}</span>
              </span>
              <input
                type="checkbox"
                className="mt-1 h-5 w-5 shrink-0 accent-accent"
                checked={form.demo_mode}
                onChange={(event) =>
                  setForm((current) =>
                    current ? { ...current, demo_mode: event.target.checked } : current,
                  )
                }
              />
            </label>

            <div className="flex items-center gap-3">
              <Button onClick={handleSave} disabled={updateMutation.isPending}>
                {t('settings.saveAction')}
              </Button>
              {updateMutation.isSuccess && (
                <Badge variant="success">{t('settings.saveSuccess')}</Badge>
              )}
              {updateMutation.isError && <Badge variant="danger">{t('settings.saveError')}</Badge>}
            </div>
          </div>
        )}
      </Card>

      <Card>
        <h2 className="mb-1 text-base font-semibold text-text">{t('settings.diagnosticsTitle')}</h2>
        <p className="mb-4 text-sm text-text-muted">{t('settings.diagnosticsDescription')}</p>

        {diagnosticsQuery.isLoading && (
          <div className="flex flex-col gap-2">
            <Skeleton className="h-9 w-full" />
            <Skeleton className="h-9 w-full" />
          </div>
        )}

        {diagnosticsQuery.isError && <ErrorState title={t('settings.loadError')} />}

        {diagnosticsQuery.data && (
          <dl className="grid grid-cols-1 gap-3 text-sm sm:grid-cols-2">
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.environment')}</dt>
              <dd className="font-medium text-text">{diagnosticsQuery.data.environment}</dd>
            </div>
            <div className="flex items-center justify-between rounded-control bg-bg px-3 py-2">
              <dt className="text-text-muted">{t('settings.pythonVersion')}</dt>
              <dd className="font-medium text-text">{diagnosticsQuery.data.python_version}</dd>
            </div>
            <div className="flex items-center justify-between gap-2 rounded-control bg-bg px-3 py-2 sm:col-span-2">
              <dt className="text-text-muted">{t('settings.platform')}</dt>
              <dd className="truncate font-medium text-text">{diagnosticsQuery.data.platform}</dd>
            </div>
            <div className="flex items-center justify-between gap-2 rounded-control bg-bg px-3 py-2 sm:col-span-2">
              <dt className="text-text-muted">{t('settings.networkBackend')}</dt>
              <dd className="font-medium text-accent-soft">
                {diagnosticsQuery.data.network.backend}
              </dd>
            </div>
            <div className="flex items-center justify-between gap-2 rounded-control bg-bg px-3 py-2 sm:col-span-2">
              <dt className="text-text-muted">{t('settings.networkFrontend')}</dt>
              <dd className="font-medium text-accent-soft">
                {diagnosticsQuery.data.network.frontend}
              </dd>
            </div>
            <div className="rounded-control border border-border px-3 py-2 sm:col-span-2">
              <p className="text-xs font-semibold uppercase tracking-wide text-text-faint">
                {t('settings.iphoneHintTitle')}
              </p>
              <p className="mt-1 text-sm text-text-muted">
                {diagnosticsQuery.data.iphone_access_hint}
              </p>
            </div>
          </dl>
        )}
      </Card>

      <Card className="mt-6">
        <h2 className="mb-1 text-base font-semibold text-text">{t('settings.resetDemoTitle')}</h2>
        <p className="mb-4 text-sm text-text-muted">{t('settings.resetDemoDescription')}</p>
        <div className="flex items-center gap-3">
          <Button
            variant="secondary"
            onClick={() => resetDemoMutation.mutate()}
            disabled={resetDemoMutation.isPending}
          >
            {t('settings.resetDemoAction')}
          </Button>
          {resetDemoMutation.isSuccess && (
            <Badge variant="success">{t('settings.resetDemoSuccess')}</Badge>
          )}
        </div>
      </Card>

      <ProvidersSection />
    </>
  )
}
