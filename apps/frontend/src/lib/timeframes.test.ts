import { describe, expect, it } from 'vitest'

import { daysForTimeframe } from './timeframes'

describe('daysForTimeframe', () => {
  const fixedNow = new Date('2026-07-15T12:00:00Z')

  it('returns the fixed day counts for the non-YTD/non-MAX timeframes', () => {
    expect(daysForTimeframe('5D', fixedNow)).toBe(5)
    expect(daysForTimeframe('1M', fixedNow)).toBe(30)
    expect(daysForTimeframe('3M', fixedNow)).toBe(90)
    expect(daysForTimeframe('6M', fixedNow)).toBe(180)
    expect(daysForTimeframe('1Y', fixedNow)).toBe(365)
  })

  it('MAX asks for the largest window the API allows', () => {
    expect(daysForTimeframe('MAX', fixedNow)).toBe(1500)
  })

  it('YTD computes the exact number of days since January 1st of the current year', () => {
    // 2026-07-15 is day 196 of a non-leap year (Jan 31 + Feb 28 + Mar 31 + Apr 30 + May 31
    // + Jun 30 + 15 = 196).
    expect(daysForTimeframe('YTD', fixedNow)).toBe(196)
  })

  it('YTD on January 1st itself returns at least 1 (never zero/negative)', () => {
    expect(daysForTimeframe('YTD', new Date('2026-01-01T00:00:00Z'))).toBeGreaterThanOrEqual(1)
  })
})
