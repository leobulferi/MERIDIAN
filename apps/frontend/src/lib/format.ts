import type { Language } from '@meridian/shared/types'

const LOCALE_MAP: Record<Language, string> = {
  it: 'it-IT',
  en: 'en-GB',
}

export function resolveLocale(language: Language): string {
  return LOCALE_MAP[language]
}

// `useGrouping` is forced to 'always' rather than left at the Intl default ('auto'):
// with 'auto', the it-IT thousands separator only appears above 10000 on newer
// ICU/CLDR data (it-IT's grouping strategy is "min2" — at least 2 digits must remain
// before the first separator), but appears from 1000 up on older ICU builds. That made
// the exact same code render "1500,00 €" on one machine's Node and "1.500,00 €" on
// another's. Forcing 'always' makes the output deterministic across Node/OS versions
// instead of depending on the runtime's bundled ICU version.
export function formatNumber(
  value: number,
  language: Language,
  options?: Intl.NumberFormatOptions,
): string {
  return new Intl.NumberFormat(resolveLocale(language), {
    useGrouping: 'always',
    ...options,
  }).format(value)
}

export function formatCurrency(value: number, language: Language, currency: string): string {
  return new Intl.NumberFormat(resolveLocale(language), {
    style: 'currency',
    currency,
    useGrouping: 'always',
  }).format(value)
}

export function formatPercent(
  value: number,
  language: Language,
  options?: Intl.NumberFormatOptions,
): string {
  return new Intl.NumberFormat(resolveLocale(language), {
    style: 'percent',
    maximumFractionDigits: 2,
    useGrouping: 'always',
    ...options,
  }).format(value)
}

export function formatDate(
  value: Date | string,
  language: Language,
  options?: Intl.DateTimeFormatOptions,
): string {
  const date = typeof value === 'string' ? new Date(value) : value
  return new Intl.DateTimeFormat(
    resolveLocale(language),
    options ?? { dateStyle: 'medium', timeStyle: 'short' },
  ).format(date)
}
