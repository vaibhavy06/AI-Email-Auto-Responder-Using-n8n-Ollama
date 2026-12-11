import { motion } from 'framer-motion'
import type { ReactNode } from 'react'

const PRIORITY_COLORS: Record<string, string> = {
  CRITICAL: 'bg-red-500/15 text-red-400',
  HIGH: 'bg-orange-500/15 text-orange-400',
  MEDIUM: 'bg-amber-500/15 text-amber-400',
  LOW: 'bg-ink-700/60 text-ink-300',
}

export function PriorityBadge({ priority }: { priority?: string | null }) {
  if (!priority) return null
  return <span className={`badge ${PRIORITY_COLORS[priority] ?? PRIORITY_COLORS.LOW}`}>{priority}</span>
}

export function CategoryBadge({ category }: { category?: string | null }) {
  if (!category) return null
  return <span className="badge bg-accent-600/15 text-accent-300">{category}</span>
}

export function StatusBadge({ status }: { status?: string | null }) {
  if (!status) return null
  const s = status.toUpperCase()
  const colors: Record<string, string> = {
    SENT: 'bg-emerald-500/15 text-emerald-400',
    PENDING_APPROVAL: 'bg-amber-500/15 text-amber-400',
    PENDING: 'bg-amber-500/15 text-amber-400',
    APPROVED: 'bg-sky-500/15 text-sky-400',
    REJECTED: 'bg-red-500/15 text-red-400',
    FAILED: 'bg-red-500/15 text-red-400',
    DRAFT_GENERATED: 'bg-violet-500/15 text-violet-400',
  }
  return <span className={`badge ${colors[s] ?? 'bg-ink-700/60 text-ink-300'}`}>{status.replace(/_/g, ' ')}</span>
}

export function StatCard({ label, value, hint, icon }: {
  label: string; value: ReactNode; hint?: string; icon?: ReactNode
}) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      className="card p-4"
    >
      <div className="flex items-center justify-between">
        <div className="text-xs text-ink-400 uppercase tracking-wide">{label}</div>
        {icon}
      </div>
      <div className="mt-2 text-2xl font-semibold">{value}</div>
      {hint && <div className="mt-1 text-xs text-ink-500">{hint}</div>}
    </motion.div>
  )
}

export function PageHeader({ title, subtitle, actions }: {
  title: string; subtitle?: string; actions?: ReactNode
}) {
  return (
    <div className="flex items-end justify-between mb-6">
      <div>
        <h1 className="text-xl font-semibold">{title}</h1>
        {subtitle && <p className="text-sm text-ink-400 mt-0.5">{subtitle}</p>}
      </div>
      {actions}
    </div>
  )
}

export function timeAgo(iso?: string | null): string {
  if (!iso) return ''
  const diff = Date.now() - new Date(iso).getTime()
  const m = Math.floor(diff / 60000)
  if (m < 1) return 'just now'
  if (m < 60) return `${m}m ago`
  const h = Math.floor(m / 60)
  if (h < 24) return `${h}h ago`
  return `${Math.floor(h / 24)}d ago`
}
