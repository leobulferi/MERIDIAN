import type { GlossaryEntry } from '@meridian/shared/types'
import { useState } from 'react'
import { useTranslation } from 'react-i18next'

import { Card } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { PageHeader } from '../components/ui/PageHeader'
import { Skeleton } from '../components/ui/Skeleton'
import { useGlossaryQuery } from '../lib/queries'

const CATEGORIES: GlossaryEntry['category'][] = [
  'returns',
  'risk',
  'indicators',
  'portfolio',
  'decisions',
]

function GlossaryCard({ entry }: { entry: GlossaryEntry }) {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)

  return (
    <Card>
      <button
        type="button"
        className="flex w-full items-center justify-between text-left"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        <span className="text-sm font-semibold text-text">
          {t(`glossary.${entry.term_id}_title`)}
        </span>
        <span className="text-text-faint">{open ? '−' : '+'}</span>
      </button>
      {open && (
        <div className="mt-3 flex flex-col gap-2 text-sm">
          <p className="text-text">{t(`glossary.${entry.term_id}_definition`)}</p>
          <p className="text-text-muted">
            <span className="font-medium text-text">{t('glossary.whyItMattersLabel')}:</span>{' '}
            {t(`glossary.${entry.term_id}_why`)}
          </p>
          <p className="text-text-muted">
            <span className="font-medium text-text">{t('glossary.limitationLabel')}:</span>{' '}
            {t(`glossary.${entry.term_id}_limitation`)}
          </p>
          <p className="text-text-muted">
            <span className="font-medium text-text">{t('glossary.exampleLabel')}:</span>{' '}
            {t(`glossary.${entry.term_id}_example`)}
          </p>
          {entry.formula && (
            <p className="font-mono text-xs text-text-faint">
              {t('glossary.formulaLabel')}: {entry.formula}
            </p>
          )}
        </div>
      )}
    </Card>
  )
}

export function LearnPage() {
  const { t } = useTranslation()
  const query = useGlossaryQuery()

  return (
    <>
      <PageHeader title={t('glossary.title')} description={t('glossary.description')} />

      {query.isLoading && (
        <div className="flex flex-col gap-3">
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
          <Skeleton className="h-16 w-full" />
        </div>
      )}

      {query.isError && <ErrorState title={t('settings.loadError')} />}

      {query.data &&
        CATEGORIES.map((category) => {
          const entries = query.data.filter((e) => e.category === category)
          if (entries.length === 0) return null
          return (
            <div key={category} className="mb-6">
              <h2 className="mb-3 text-base font-semibold text-text">
                {t(`glossary.category_${category}`)}
              </h2>
              <div className="flex flex-col gap-2">
                {entries.map((entry) => (
                  <GlossaryCard key={entry.term_id} entry={entry} />
                ))}
              </div>
            </div>
          )
        })}
    </>
  )
}
