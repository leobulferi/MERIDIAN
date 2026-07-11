import { Route, Routes } from 'react-router-dom'

import { AppShell } from './app/AppShell'
import { ComingLaterPage } from './pages/ComingLaterPage'
import { HomePage } from './pages/HomePage'
import { SettingsPage } from './pages/SettingsPage'

function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route path="/" element={<HomePage />} />
        <Route path="/portfolio" element={<ComingLaterPage titleKey="nav.portfolio" />} />
        <Route path="/markets" element={<ComingLaterPage titleKey="nav.markets" />} />
        <Route path="/learn" element={<ComingLaterPage titleKey="nav.learn" />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Route>
    </Routes>
  )
}

export default App
