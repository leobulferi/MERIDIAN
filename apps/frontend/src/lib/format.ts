import type { Language } from '@meridian/shared/types'

const LOCALE_MAP: Record<Language, string> = {
  it: 'it-IT',
  en: 'en-GB',
}

export function resolveLocale(language: Language): string {
  return LOCALE_MAP[language]
}

export function formatNumber(
  value: number,
  language: Language,
  options?: Intl.NumberFormatOptions,
): string {
  return new Intl.NumberFormat(resolveLocale(language), options).format(value)
}

export function formatCurrency(value: number, language: Language, currency: string): string {
  return new Intl.NumberFormat(resolveLocale(language), {
    style: 'currency',
    currency,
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
