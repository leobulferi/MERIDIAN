import type { Language, OhlcvBar } from '@meridian/shared/types'
import { useTranslation } from 'react-i18next'

import { formatDate, formatNumber } from '../lib/format'

interface PriceChartProps {
  bars: OhlcvBar[]
  currency: string
}

const WIDTH = 600
const HEIGHT = 200
const PADDING = 8

/** A minimal hand-rolled SVG line chart (no charting library dependency — the lightest
 * possible option, matching Low Resource Mode / target-hardware constraints for a
 * single-series daily close-price line). Downsampling for long ranges happens server-side
 * (the API already returns a bounded `days` window), so this only needs to render points.
 */
export function PriceChart({ bars, currency }: PriceChartProps) {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language

  if (bars.length === 0) {
    return <p className="text-sm text-text-muted">{t('markets.noHistory')}</p>
  }

  const closes = bars.map((b) => b.close)
  const min = Math.min(...closes)
  const max = Math.max(...closes)
  const range = max - min || 1

  const points = bars.map((bar, index) => {
    const x = PADDING + (index / Math.max(1, bars.length - 1)) * (WIDTH - PADDING * 2)
    const y = HEIGHT - PADDING - ((bar.close - min) / range) * (HEIGHT - PADDING * 2)
    return `${x.toFixed(1)},${y.toFixed(1)}`
  })

  // Safe: the `bars.length === 0` guard above already returned for the empty case.
  const first = bars[0]!
  const last = bars[bars.length - 1]!

  return (
    <div>
      <svg
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-40 w-full"
        role="img"
        aria-label={t('markets.priceHistory', { days: bars.length })}
      >
        <polyline
          points={points.join(' ')}
          fill="none"
          stroke="var(--color-accent)"
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
      </svg>
      <div className="mt-2 flex justify-between text-xs text-text-muted">
        <span>
          {formatDate(first.trading_date, language, { dateStyle: 'medium' })} —{' '}
          {formatNumber(first.close, language, { maximumFractionDigits: 2 })} {currency}
        </span>
        <span>
          {formatDate(last.trading_date, language, { dateStyle: 'medium' })} —{' '}
          {formatNumber(last.close, language, { maximumFractionDigits: 2 })} {currency}
        </span>
      </div>
    </div>
  )
}
