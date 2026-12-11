import { Navigate, Route, Routes } from 'react-router-dom'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import Inbox from './pages/Inbox'
import EmailDetail from './pages/EmailDetail'
import Approvals from './pages/Approvals'
import Drafts from './pages/Drafts'
import Sent from './pages/Sent'
import Analytics from './pages/Analytics'
import Settings from './pages/Settings'
import SystemHealth from './pages/SystemHealth'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<Overview />} />
        <Route path="inbox" element={<Inbox />} />
        <Route path="emails/:id" element={<EmailDetail />} />
        <Route path="approvals" element={<Approvals />} />
        <Route path="drafts" element={<Drafts />} />
        <Route path="sent" element={<Sent />} />
        <Route path="analytics" element={<Analytics />} />
        <Route path="settings" element={<Settings />} />
        <Route path="health" element={<SystemHealth />} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
