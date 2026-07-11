import { useTranslation } from 'react-i18next'

import { EmptyState } from '../components/ui/EmptyState'
import { PageHeader } from '../components/ui/PageHeader'

interface ComingLaterPageProps {
  titleKey: string
}

export function ComingLaterPage({ titleKey }: ComingLaterPageProps) {
  const { t } = useTranslation()

  return (
    <>
      <PageHeader title={t(titleKey)} />
      <EmptyState title={t('comingLater.title')} description={t('comingLater.description')} />
    </>
  )
}
