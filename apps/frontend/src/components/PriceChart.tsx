import type { Language, OhlcvBar } from '@meridian/shared/types'
import { type PointerEvent as ReactPointerEvent, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { formatDate, formatNumber } from '../lib/format'
import {
  CHART_HEIGHT,
  CHART_PADDING,
  CHART_WIDTH,
  resolveHoverIndex,
  xForIndex,
} from '../lib/priceChart'

interface PriceChartProps {
  bars: OhlcvBar[]
  currency: string
}

const WIDTH = CHART_WIDTH
const HEIGHT = CHART_HEIGHT
const PADDING = CHART_PADDING

/** A minimal hand-rolled SVG line chart (no charting library dependency — the lightest
 * possible option, matching Low Resource Mode / target-hardware constraints for a
 * single-series daily close-price line). Downsampling for long ranges happens server-side
 * (the API already returns a bounded, possibly-thinned `bars` window — see
 * `history.downsampled`), so this only needs to render the points it's given.
 *
 * Hover/touch: Pointer Events (not separate mouse/touch handlers) drive a crosshair +
 * tooltip showing the exact date/price at the pointer — Pointer Events fire uniformly for
 * mouse, touch, and pen, so the same handler covers desktop hover and iPhone tap/drag.
 */
export function PriceChart({ bars, currency }: PriceChartProps) {
  const { t, i18n } = useTranslation()
  const language = i18n.language as Language
  const svgRef = useRef<SVGSVGElement>(null)
  const [hoverIndex, setHoverIndex] = useState<number | null>(null)

  if (bars.length === 0) {
    return <p className="text-sm text-text-muted">{t('markets.noHistory')}</p>
  }

  const closes = bars.map((b) => b.close)
  const min = Math.min(...closes)
  const max = Math.max(...closes)
  const range = max - min || 1

  const points = bars.map((bar, index) => ({
    x: xForIndex(index, bars.length),
    y: HEIGHT - PADDING - ((bar.close - min) / range) * (HEIGHT - PADDING * 2),
  }))

  // Safe: the `bars.length === 0` guard above already returned for the empty case.
  const first = bars[0]!
  const last = bars[bars.length - 1]!
  const hoverPoint = hoverIndex !== null ? points[hoverIndex] : null
  const hoverBar = hoverIndex !== null ? bars[hoverIndex] : null

  function updateHoverFromClientX(clientX: number) {
    const svg = svgRef.current
    if (!svg) return
    const rect = svg.getBoundingClientRect()
    if (rect.width === 0) return
    const svgX = ((clientX - rect.left) / rect.width) * WIDTH
    setHoverIndex(resolveHoverIndex(svgX, bars.length))
  }

  function handlePointerMove(event: ReactPointerEvent<SVGSVGElement>) {
    updateHoverFromClientX(event.clientX)
  }

  function handlePointerLeave() {
    setHoverIndex(null)
  }

  return (
    <div>
      <svg
        ref={svgRef}
        viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
        className="h-40 w-full touch-none"
        role="img"
        aria-label={t('markets.priceHistory', { days: bars.length })}
        onPointerDown={handlePointerMove}
        onPointerMove={handlePointerMove}
        onPointerLeave={handlePointerLeave}
      >
        <polyline
          points={points.map((p) => `${p.x.toFixed(1)},${p.y.toFixed(1)}`).join(' ')}
          fill="none"
          stroke="var(--color-accent)"
          strokeWidth={2}
          strokeLinejoin="round"
          strokeLinecap="round"
        />
        {hoverPoint && (
          <g data-testid="price-chart-crosshair">
            <line
              x1={hoverPoint.x}
              y1={PADDING}
              x2={hoverPoint.x}
              y2={HEIGHT - PADDING}
              stroke="var(--color-text-muted)"
              strokeWidth={1}
              strokeDasharray="4 3"
            />
            <circle
              cx={hoverPoint.x}
              cy={hoverPoint.y}
              r={4}
              fill="var(--color-accent)"
              stroke="var(--color-bg)"
              strokeWidth={1.5}
            />
          </g>
        )}
      </svg>

      {hoverBar ? (
        <div className="mt-2 text-center text-xs text-text" data-testid="price-chart-tooltip">
          <span className="font-medium">
            {formatDate(hoverBar.trading_date, language, { dateStyle: 'medium' })}
          </span>{' '}
          —{' '}
          <span className="font-medium">
            {formatNumber(hoverBar.close, language, { maximumFractionDigits: 2 })} {currency}
          </span>
        </div>
      ) : (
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
      )}
    </div>
  )
}
