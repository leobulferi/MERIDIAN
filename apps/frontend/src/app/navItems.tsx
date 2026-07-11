import type { ComponentType, SVGProps } from 'react'

import { HomeIcon, LearnIcon, MarketsIcon, PortfolioIcon, SettingsIcon } from '../components/icons'

export interface NavItem {
  to: string
  labelKey: string
  Icon: ComponentType<SVGProps<SVGSVGElement>>
  /** Screens beyond Home/Settings are honest "coming later" placeholders in Phase 1. */
  implemented: boolean
}

export const NAV_ITEMS: NavItem[] = [
  { to: '/', labelKey: 'nav.home', Icon: HomeIcon, implemented: true },
  { to: '/portfolio', labelKey: 'nav.portfolio', Icon: PortfolioIcon, implemented: false },
  { to: '/markets', labelKey: 'nav.markets', Icon: MarketsIcon, implemented: false },
  { to: '/learn', labelKey: 'nav.learn', Icon: LearnIcon, implemented: false },
  { to: '/settings', labelKey: 'nav.settings', Icon: SettingsIcon, implemented: true },
]
