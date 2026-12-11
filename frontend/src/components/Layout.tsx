import { NavLink, Outlet } from 'react-router-dom'
import { motion } from 'framer-motion'
import {
  LayoutDashboard, Inbox as InboxIcon, MailCheck, FileEdit, ListChecks,
  Send, BarChart3, Settings as SettingsIcon, HeartPulse, Zap,
} from 'lucide-react'

const NAV = [
  { to: '/', label: 'Overview', icon: LayoutDashboard, end: true },
  { to: '/inbox', label: 'Inbox', icon: InboxIcon },
  { to: '/approvals', label: 'Approval Queue', icon: ListChecks },
  { to: '/drafts', label: 'AI Drafts', icon: FileEdit },
  { to: '/sent', label: 'Sent', icon: Send },
  { to: '/analytics', label: 'Analytics', icon: BarChart3 },
  { to: '/settings', label: 'Settings', icon: SettingsIcon },
  { to: '/health', label: 'System Health', icon: HeartPulse },
]

export default function Layout() {
  return (
    <div className="flex min-h-screen">
      <aside className="w-60 shrink-0 border-r border-ink-800 bg-ink-900/50 flex flex-col">
        <div className="px-5 py-5 flex items-center gap-2.5 border-b border-ink-800">
          <div className="w-8 h-8 rounded-lg bg-accent-600 flex items-center justify-center">
            <Zap className="w-4 h-4 text-white" />
          </div>
          <div>
            <div className="text-sm font-semibold leading-tight">LAER</div>
            <div className="text-[11px] text-ink-400 leading-tight">Local AI Email Responder</div>
          </div>
        </div>
        <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
          {NAV.map(({ to, label, icon: Icon, end }) => (
            <NavLink
              key={to}
              to={to}
              end={end}
              className={({ isActive }) =>
                `flex items-center gap-3 px-3 py-2 rounded-lg text-sm transition-colors ${
                  isActive ? 'bg-accent-600/15 text-accent-300' : 'text-ink-400 hover:text-ink-100 hover:bg-ink-800/60'
                }`
              }
            >
              <Icon className="w-4 h-4" />
              {label}
            </NavLink>
          ))}
        </nav>
        <div className="px-5 py-4 border-t border-ink-800 text-[11px] text-ink-500">
          Powered locally by Ollama
        </div>
      </aside>
      <main className="flex-1 overflow-y-auto">
        <motion.div
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25 }}
          className="max-w-6xl mx-auto px-6 py-6"
        >
          <Outlet />
        </motion.div>
      </main>
    </div>
  )
}
