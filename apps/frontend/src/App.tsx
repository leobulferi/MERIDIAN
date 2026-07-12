import { Route, Routes } from 'react-router-dom'

import { AppShell } from './app/AppShell'
import { ComingLaterPage } from './pages/ComingLaterPage'
import { HomePage } from './pages/HomePage'
import { OnboardingPage } from './pages/OnboardingPage'
import { PortfolioDetailPage } from './pages/portfolio/PortfolioDetailPage'
import { PortfolioListPage } from './pages/portfolio/PortfolioListPage'
import { SettingsPage } from './pages/SettingsPage'

function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/onboarding" element={<OnboardingPage />} />
        <Route path="/portfolio" element={<PortfolioListPage />} />
        <Route path="/portfolio/:id" element={<PortfolioDetailPage />} />
        <Route path="/markets" element={<ComingLaterPage titleKey="nav.markets" />} />
        <Route path="/learn" element={<ComingLaterPage titleKey="nav.learn" />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  )
}

export default App
