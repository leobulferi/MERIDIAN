import type { ReactNode } from 'react'
import { useTranslation } from 'react-i18next'

import { Tooltip } from './ui/Tooltip'

interface GlossaryTermProps {
  termId: string
  children: ReactNode
}

/** Underlines a term and shows its beginner definition + why-it-matters on
 * hover/focus — CLAUDE.md §8: every advanced term needs a glossary tooltip. */
export function GlossaryTerm({ termId, children }: GlossaryTermProps) {
  const { t } = useTranslation()

  return (
    <Tooltip
      content={
        <span className="flex max-w-xs flex-col gap-1">
          <span className="font-semibold">{t(`glossary.${termId}_title`)}</span>
          <span>{t(`glossary.${termId}_definition`)}</span>
        </span>
      }
    >
      <span className="cursor-help underline decoration-dotted decoration-text-faint underline-offset-2">
        {children}
      </span>
    </Tooltip>
  )
}
