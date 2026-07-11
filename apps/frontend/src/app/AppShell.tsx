import { useTranslation } from 'react-i18next'
import { NavLink, Outlet } from 'react-router-dom'

import { DemoBadge } from '../components/DemoBadge'
import { Logo } from '../components/Logo'
import { NAV_ITEMS } from './navItems'

function navLinkClassName(isActive: boolean) {
  return `flex items-center gap-3 rounded-control px-3 py-2 text-sm font-medium transition-colors ${
    isActive
      ? 'bg-accent/15 text-accent-soft'
      : 'text-text-muted hover:bg-surface-hover hover:text-text'
  }`
}

export function AppShell() {
  const { t } = useTranslation()

  return (
    <div className="flex min-h-svh flex-col md:flex-row">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-border bg-surface p-4 md:flex">
        <div className="mb-6 px-2">
          <Logo />
        </div>
        <nav className="flex flex-col gap-1" aria-label={t('nav.home')}>
          {NAV_ITEMS.map(({ to, labelKey, Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) => navLinkClassName(isActive)}
            >
              <Icon className="h-5 w-5" />
              {t(labelKey)}
            </NavLink>
          ))}
        </nav>
        <div className="mt-auto flex px-2 pt-4">
          <DemoBadge />
        </div>
      </aside>

      <div className="flex min-h-svh flex-1 flex-col">
        <header className="flex items-center justify-between border-b border-border bg-surface px-4 py-3 md:hidden">
          <Logo />
          <DemoBadge />
        </header>

        <main className="flex-1 px-4 py-6 pb-24 md:px-8 md:py-8 md:pb-8">
          <div className="mx-auto max-w-4xl">
            <Outlet />
          </div>
        </main>

        <nav
          className="fixed inset-x-0 bottom-0 z-10 flex border-t border-border bg-surface md:hidden"
          aria-label={t('nav.home')}
        >
          {NAV_ITEMS.map(({ to, labelKey, Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === '/'}
              className={({ isActive }) =>
                `flex flex-1 flex-col items-center gap-0.5 py-2 text-[11px] font-medium ${
                  isActive ? 'text-accent-soft' : 'text-text-muted'
                }`
              }
            >
              <Icon className="h-5 w-5" />
              {t(labelKey)}
            </NavLink>
          ))}
        </nav>
      </div>
    </div>
  )
}
