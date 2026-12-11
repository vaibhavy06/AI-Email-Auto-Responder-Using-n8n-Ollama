import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { api } from '../services/api'
import { PageHeader, StatCard, CategoryBadge, PriorityBadge } from '../components/bits'
import { Inbox, FileEdit, ListChecks, Send, AlertTriangle, RefreshCw } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

export default function Overview() {
  const nav = useNavigate()
  const { data: stats } = useQuery({ queryKey: ['overview'], queryFn: api.overview })
  const { data: cats } = useQuery({ queryKey: ['categories'], queryFn: api.categories })
  const { data: act } = useQuery({ queryKey: ['activity'], queryFn: () => api.activity(14) })
  const { data: approvals } = useQuery({ queryKey: ['approvals'], queryFn: () => api.approvals('pending') })

  const chartData = act?.activity ?? []
  const maxCat = Math.max(1, ...(cats?.categories ?? []).map(c => c.count))

  return (
    <div>
      <PageHeader
        title="Overview"
        subtitle="Your inbox, intelligently managed — powered locally."
        actions={
          <button className="btn-ghost" onClick={() => nav('/health')}>
            <RefreshCw className="w-4 h-4" /> System status
          </button>
        }
      />

      <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-6">
        <StatCard label="Emails processed" value={stats?.total_emails ?? '—'} icon={<Inbox className="w-4 h-4 text-ink-500" />} />
        <StatCard label="Pending approvals" value={stats?.pending_approvals ?? '—'} hint="human review required" icon={<ListChecks className="w-4 h-4 text-amber-400" />} />
        <StatCard label="AI drafts" value={stats?.drafts ?? '—'} icon={<FileEdit className="w-4 h-4 text-violet-400" />} />
        <StatCard label="Sent" value={stats?.sent ?? '—'} icon={<Send className="w-4 h-4 text-emerald-400" />} />
        <StatCard label="Needs reply" value={stats?.requires_reply ?? '—'} />
        <StatCard label="Unprocessed" value={stats?.unprocessed ?? '—'} />
        <StatCard label="Rejected" value={stats?.rejected ?? '—'} />
        <StatCard label="Failures" value={stats?.failed ?? '—'} icon={<AlertTriangle className="w-4 h-4 text-red-400" />} />
      </div>

      <div className="grid md:grid-cols-3 gap-4">
        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.05 }} className="card p-5 md:col-span-2">
          <h2 className="text-sm font-semibold mb-4">Email activity (14 days)</h2>
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <defs>
                  <linearGradient id="g" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="#5b73fc" stopOpacity={0.4} />
                    <stop offset="100%" stopColor="#5b73fc" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid stroke="#2b3542" strokeDasharray="3 3" />
                <XAxis dataKey="date" tick={{ fill: '#64748b', fontSize: 11 }} />
                <YAxis tick={{ fill: '#64748b', fontSize: 11 }} allowDecimals={false} />
                <Tooltip contentStyle={{ background: '#1b2230', border: '1px solid #2b3542', borderRadius: 8, fontSize: 12 }} />
                <Area type="monotone" dataKey="count" stroke="#5b73fc" fill="url(#g)" strokeWidth={2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </motion.div>

        <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }} className="card p-5">
          <h2 className="text-sm font-semibold mb-4">Categories</h2>
          <div className="space-y-2.5">
            {(cats?.categories ?? []).length === 0 && (
              <p className="text-sm text-ink-500">No classified emails yet.</p>
            )}
            {(cats?.categories ?? []).map(c => (
              <div key={c.name} className="flex items-center gap-3">
                <CategoryBadge category={c.name} />
                <div className="flex-1 h-1.5 bg-ink-800 rounded-full overflow-hidden">
                  <motion.div
                    initial={{ width: 0 }} animate={{ width: `${(c.count / maxCat) * 100}%` }}
                    transition={{ duration: 0.6 }}
                    className="h-full bg-accent-500 rounded-full"
                  />
                </div>
                <span className="text-xs text-ink-400 w-6 text-right">{c.count}</span>
              </div>
            ))}
          </div>
        </motion.div>
      </div>

      <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.15 }} className="card p-5 mt-4">
        <div className="flex items-center justify-between mb-3">
          <h2 className="text-sm font-semibold">Pending approvals</h2>
          <button className="text-xs text-accent-400 hover:underline" onClick={() => nav('/approvals')}>View all</button>
        </div>
        <div className="divide-y divide-ink-800">
          {(approvals?.items ?? []).slice(0, 5).map(a => (
            <button key={a.id} onClick={() => nav('/approvals')} className="w-full text-left py-2.5 flex items-center gap-3 hover:bg-ink-800/40 -mx-2 px-2 rounded-lg transition-colors">
              <div className="min-w-0 flex-1">
                <div className="text-sm truncate">{a.draft.email?.subject ?? '(no subject)'}</div>
                <div className="text-xs text-ink-500 truncate">{a.draft.email?.sender}</div>
              </div>
              <PriorityBadge priority={a.draft.classification?.priority} />
            </button>
          ))}
          {(approvals?.items ?? []).length === 0 && (
            <p className="text-sm text-ink-500 py-3">Nothing waiting for review.</p>
          )}
        </div>
      </motion.div>
    </div>
  )
}
