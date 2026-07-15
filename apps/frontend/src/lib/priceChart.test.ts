import { describe, expect, it } from 'vitest'

import { CHART_PADDING, CHART_WIDTH, resolveHoverIndex, xForIndex } from './priceChart'

describe('resolveHoverIndex', () => {
  it('resolves the leftmost edge to index 0', () => {
    expect(resolveHoverIndex(CHART_PADDING, 10)).toBe(0)
  })

  it('resolves the rightmost edge to the last index', () => {
    expect(resolveHoverIndex(CHART_WIDTH - CHART_PADDING, 10)).toBe(9)
  })

  it('resolves the midpoint to the middle-ish index', () => {
    expect(resolveHoverIndex(CHART_WIDTH / 2, 11)).toBe(5)
  })

  it('clamps out-of-range x below the chart to index 0', () => {
    expect(resolveHoverIndex(-1000, 10)).toBe(0)
  })

  it('clamps out-of-range x above the chart to the last index', () => {
    expect(resolveHoverIndex(10_000, 10)).toBe(9)
  })

  it('always returns index 0 for a single-bar series', () => {
    expect(resolveHoverIndex(CHART_WIDTH / 2, 1)).toBe(0)
  })

  it('is the exact inverse of xForIndex at each bar position', () => {
    const count = 20
    for (let i = 0; i < count; i++) {
      expect(resolveHoverIndex(xForIndex(i, count), count)).toBe(i)
    }
  })
})
