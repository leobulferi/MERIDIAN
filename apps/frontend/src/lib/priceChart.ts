// Shared constants/pure math for PriceChart's hover/crosshair — kept in their own module
// (not co-exported from the component file) so Fast Refresh only has to reload the
// component when it changes, and so this logic is unit-testable without React.

export const CHART_WIDTH = 600
export const CHART_HEIGHT = 200
export const CHART_PADDING = 8

export function xForIndex(index: number, count: number): number {
  return CHART_PADDING + (index / Math.max(1, count - 1)) * (CHART_WIDTH - CHART_PADDING * 2)
}

/** Pure nearest-point resolution: given an x position in the SVG's own coordinate space
 * (0..CHART_WIDTH, e.g. already converted from a pointer's clientX via the element's
 * rendered bounding box) and the number of bars, returns the closest bar index, clamped
 * in range.
 */
export function resolveHoverIndex(svgX: number, barsCount: number): number {
  if (barsCount <= 1) return 0
  const ratio = (svgX - CHART_PADDING) / (CHART_WIDTH - CHART_PADDING * 2)
  const index = Math.round(ratio * (barsCount - 1))
  return Math.min(barsCount - 1, Math.max(0, index))
}
