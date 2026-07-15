export type TimeframeKey = '5D' | '1M' | '3M' | '6M' | 'YTD' | '1Y' | 'MAX'

// EOD-only data (CLAUDE.md §1 "never fabricate"): no 1D option here — a fake intraday
// view would misrepresent what this data actually is. The latest-quote card above the
// chart already covers "what's the price right now" honestly.
export const TIMEFRAMES: TimeframeKey[] = ['5D', '1M', '3M', '6M', 'YTD', '1Y', 'MAX']

/** Trading-day window for each timeframe. YTD is computed from today's actual date;
 * MAX asks for as much as the API allows (currently clamped server-side at 1500 days).
 */
export function daysForTimeframe(key: TimeframeKey, now: Date = new Date()): number {
  switch (key) {
    case '5D':
      return 5
    case '1M':
      return 30
    case '3M':
      return 90
    case '6M':
      return 180
    case 'YTD': {
      const startOfYear = new Date(now.getFullYear(), 0, 1)
      const diffDays = Math.ceil((now.getTime() - startOfYear.getTime()) / (1000 * 60 * 60 * 24))
      return Math.max(1, diffDays)
    }
    case '1Y':
      return 365
    case 'MAX':
      return 1500
  }
}
