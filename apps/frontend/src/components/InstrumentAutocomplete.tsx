import type { InstrumentSearchResult } from '@meridian/shared/types'
import { useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

import { useSearchMarketInstruments } from '../lib/queries'
import { Badge } from './ui/Badge'
import { Input } from './ui/Input'

interface InstrumentAutocompleteProps {
  label: string
  hint?: string
  selected: InstrumentSearchResult | null
  onSelect: (result: InstrumentSearchResult) => void
  onClear: () => void
}

/** Debounced search-as-you-type over `/market-data/search` (real + DEMO instruments,
 * US and Italian listings alike, each with its exchange) — keyboard-navigable, so
 * selecting an instrument fills in everything identifying it (name/ticker/exchange/asset
 * class) without the user ever typing an asset class themselves.
 */
export function InstrumentAutocomplete({
  label,
  hint,
  selected,
  onSelect,
  onClear,
}: InstrumentAutocompleteProps) {
  const { t } = useTranslation()
  const [query, setQuery] = useState('')
  const [debouncedQuery, setDebouncedQuery] = useState('')
  const [isOpen, setIsOpen] = useState(false)
  const [highlightedIndex, setHighlightedIndex] = useState(0)
  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const timeout = setTimeout(() => setDebouncedQuery(query), 300)
    return () => clearTimeout(timeout)
  }, [query])

  const searchQuery = useSearchMarketInstruments(debouncedQuery)
  const results = searchQuery.data ?? []
  const showDropdown = isOpen && debouncedQuery.trim().length >= 1

  useEffect(() => {
    setHighlightedIndex(0)
  }, [results.length])

  useEffect(() => {
    function handleClickOutside(event: MouseEvent) {
      if (containerRef.current && !containerRef.current.contains(event.target as Node)) {
        setIsOpen(false)
      }
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  function selectResult(result: InstrumentSearchResult) {
    onSelect(result)
    setQuery('')
    setDebouncedQuery('')
    setIsOpen(false)
  }

  function handleKeyDown(event: React.KeyboardEvent<HTMLInputElement>) {
    if (!showDropdown || results.length === 0) return
    if (event.key === 'ArrowDown') {
      event.preventDefault()
      setHighlightedIndex((i) => Math.min(i + 1, results.length - 1))
    } else if (event.key === 'ArrowUp') {
      event.preventDefault()
      setHighlightedIndex((i) => Math.max(i - 1, 0))
    } else if (event.key === 'Enter') {
      event.preventDefault()
      const result = results[highlightedIndex]
      if (result) selectResult(result)
    } else if (event.key === 'Escape') {
      setIsOpen(false)
    }
  }

  if (selected) {
    return (
      <div className="flex flex-col gap-1.5 sm:col-span-3">
        <span className="text-sm font-medium text-text">{label}</span>
        <div className="flex flex-wrap items-center gap-2 rounded-control border border-border bg-bg px-3 py-2">
          <Badge variant="accent">{selected.symbol}</Badge>
          <span className="text-sm text-text">{selected.name}</span>
          {selected.exchange && (
            <span className="text-xs text-text-muted">{selected.exchange}</span>
          )}
          <button
            type="button"
            onClick={onClear}
            className="ml-auto text-xs font-medium text-accent-soft underline underline-offset-2"
          >
            {t('portfolio.changeInstrument')}
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="relative flex flex-col gap-1.5 sm:col-span-3" ref={containerRef}>
      <Input
        label={label}
        hint={hint}
        value={query}
        onChange={(e) => {
          setQuery(e.target.value)
          setIsOpen(true)
        }}
        onFocus={() => setIsOpen(true)}
        onKeyDown={handleKeyDown}
        placeholder={t('portfolio.searchInstrumentPlaceholder')}
        role="combobox"
        aria-expanded={showDropdown}
        aria-autocomplete="list"
      />
      {showDropdown && (
        <ul className="absolute top-full z-10 mt-1 max-h-64 w-full overflow-y-auto rounded-control border border-border bg-surface shadow-lg">
          {searchQuery.isLoading && (
            <li className="px-3 py-2 text-sm text-text-muted">{t('common.loading')}</li>
          )}
          {!searchQuery.isLoading && results.length === 0 && (
            <li className="px-3 py-2 text-sm text-text-muted">
              {t('portfolio.searchInstrumentEmpty')}
            </li>
          )}
          {results.map((result, index) => (
            <li key={`${result.symbol}-${result.exchange ?? ''}`}>
              <button
                type="button"
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => selectResult(result)}
                onMouseEnter={() => setHighlightedIndex(index)}
                className={`flex w-full flex-wrap items-center gap-2 px-3 py-2 text-left text-sm ${
                  index === highlightedIndex ? 'bg-surface-hover' : ''
                }`}
              >
                <span className="font-medium text-text">{result.symbol}</span>
                <span className="text-text-muted">{result.name}</span>
                {result.exchange && (
                  <span className="ml-auto text-xs text-text-faint">{result.exchange}</span>
                )}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
