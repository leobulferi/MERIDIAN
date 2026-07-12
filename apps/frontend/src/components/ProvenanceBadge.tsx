import type { FreshnessCategory } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'

import { Badge } from './ui/Badge'

function variantFor(freshness: FreshnessCategory): 'success' | 'warning' | 'accent' | 'neutral' {
  if (freshness === 'realtime' || freshness === 'eod') return 'success'
  if (freshness === 'delayed' || freshness === 'cached') return 'warning'
  if (freshness === 'demo' || freshness === 'simulated') return 'accent'
  return 'neutral'
}

interface ProvenanceBadgeProps {
  freshness: FreshnessCategory
}

/** Compact inline freshness label — always shown next to any market-derived number,
 * per CLAUDE.md §4/§5 ("provenance is mandatory", "confidence must decrease, never rise"). */
export function ProvenanceBadge({ freshness }: ProvenanceBadgeProps) {
  const { t } = useTranslation()
  return <Badge variant={variantFor(freshness)}>{t(`provenance.freshness_${freshness}`)}</Badge>
}
