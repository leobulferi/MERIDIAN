import { useTranslation } from 'react-i18next'

import { useHealthQuery } from '../lib/queries'
import { Badge } from './ui/Badge'

export function DemoBadge() {
  const { t } = useTranslation()
  const { data } = useHealthQuery()

  if (!data?.demo_mode) return null

  return <Badge variant="accent">{t('badges.demo')}</Badge>
}
