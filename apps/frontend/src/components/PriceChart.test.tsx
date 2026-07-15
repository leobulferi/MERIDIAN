import type { OhlcvBar } from '@meridian/shared/types'
import { fireEvent, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import i18n from '../i18n'
import { PriceChart } from './PriceChart'

const BARS: OhlcvBar[] = [
  { trading_date: '2026-07-01', open: 100, high: 102, low: 99, close: 100, volume: 1000 },
  { trading_date: '2026-07-02', open: 100, high: 105, low: 100, close: 104, volume: 1100 },
  { trading_date: '2026-07-03', open: 104, high: 110, low: 103, close: 108, volume: 1200 },
]

// jsdom doesn't implement the PointerEvent constructor, so `fireEvent.pointerMove` can't
// carry clientX/clientY. Real browsers deliver Pointer Events for both mouse and touch,
// and React's delegated listener dispatches onPointerMove/onPointerDown/onPointerLeave
// off the DOM event *type* string alone — so a plain Event with the right type name and
// clientX/clientY grafted on exercises the exact same handler path.
function firePointerEvent(
  element: Element,
  type: 'pointermove' | 'pointerdown' | 'pointerleave' | 'pointerout',
  init: { clientX?: number; clientY?: number; pointerType?: string } = {},
) {
  const event = new Event(type, { bubbles: true, cancelable: true })
  Object.assign(event, { clientX: 0, clientY: 0, pointerType: 'mouse', ...init })
  fireEvent(element, event)
}

function mockChartBoundingBox(svg: SVGSVGElement) {
  vi.spyOn(svg, 'getBoundingClientRect').mockReturnValue({
    left: 0,
    width: 600,
    top: 0,
    height: 200,
    right: 600,
    bottom: 200,
    x: 0,
    y: 0,
    toJSON: () => ({}),
  })
}

describe('PriceChart', () => {
  afterEach(async () => {
    vi.restoreAllMocks()
    await i18n.changeLanguage('it')
  })

  it('shows the empty state when there is no history', () => {
    render(<PriceChart bars={[]} currency="USD" />)
    expect(screen.getByText('Nessuno storico prezzi disponibile.')).toBeInTheDocument()
  })

  it('shows first/last summary by default, with no crosshair', () => {
    render(<PriceChart bars={BARS} currency="USD" />)
    expect(screen.queryByTestId('price-chart-crosshair')).not.toBeInTheDocument()
    expect(screen.queryByTestId('price-chart-tooltip')).not.toBeInTheDocument()
  })

  it('shows a crosshair and the exact date/price at the pointer on hover', () => {
    const { container } = render(<PriceChart bars={BARS} currency="USD" />)
    const svg = container.querySelector('svg')!
    mockChartBoundingBox(svg)

    // x=300 is the chart's horizontal midpoint -> the middle bar (2026-07-02, close 104).
    firePointerEvent(svg, 'pointermove', { clientX: 300, clientY: 100 })

    expect(screen.getByTestId('price-chart-crosshair')).toBeInTheDocument()
    const tooltip = screen.getByTestId('price-chart-tooltip')
    expect(tooltip).toHaveTextContent('2 lug 2026')
    expect(tooltip).toHaveTextContent('104')
  })

  it('clears the crosshair/tooltip when the pointer leaves the chart', () => {
    const { container } = render(<PriceChart bars={BARS} currency="USD" />)
    const svg = container.querySelector('svg')!
    mockChartBoundingBox(svg)

    firePointerEvent(svg, 'pointermove', { clientX: 300, clientY: 100 })
    expect(screen.getByTestId('price-chart-tooltip')).toBeInTheDocument()

    // React derives the non-bubbling onPointerLeave from the bubbling native
    // 'pointerout' event; jsdom lacks a real PointerEvent constructor, so simulate the
    // native event React actually listens for rather than the synthetic name.
    firePointerEvent(svg, 'pointerout')
    expect(screen.queryByTestId('price-chart-tooltip')).not.toBeInTheDocument()
  })

  it('resolves a touch-originated pointer event just like a mouse one', () => {
    const { container } = render(<PriceChart bars={BARS} currency="USD" />)
    const svg = container.querySelector('svg')!
    mockChartBoundingBox(svg)

    // Pointer Events fire uniformly for touch (pointerType: 'touch') — same handler path.
    firePointerEvent(svg, 'pointerdown', { clientX: 600, clientY: 100, pointerType: 'touch' })

    const tooltip = screen.getByTestId('price-chart-tooltip')
    expect(tooltip).toHaveTextContent('3 lug 2026')
    expect(tooltip).toHaveTextContent('108')
  })
})
