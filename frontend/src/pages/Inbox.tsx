import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import { PageHeader, PriorityBadge, CategoryBadge, StatusBadge, timeAgo } from '../components/bits'
import { RefreshCw, Search } from 'lucide-react'
import { useMutation, useQueryClient } from '@tanstack/react-query'

export default function Inbox() {
  const nav = useNavigate()
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [priority, setPriority] = useState('')
  const [category, setCategory] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)

  const { data, isLoading } = useQuery({
    queryKey: ['emails', search, priority, category, status, page],
    queryFn: () => api.emails({ search, priority, category, status, page, page_size: 20 }),
  })
  const sync = useMutation({
    mutationFn: api.syncEmails,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['emails'] }),
  })

  return (
    <div>
      <PageHeader
        title="Inbox"
        subtitle="All ingested emails with AI classification."
        actions={
          <button className="btn-primary" onClick={() => sync.mutate()} disabled={sync.isPending}>
            <RefreshCw className={`w-4 h-4 ${sync.isPending ? 'animate-spin' : ''}`} />
            {sync.isPending ? 'Syncing…' : 'Sync Gmail'}
          </button>
        }
      />

      <div className="flex flex-wrap gap-2 mb-4">
        <div className="relative flex-1 min-w-56">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-ink-500" />
          <input
            className="input pl-9"
            placeholder="Search sender, subject, body…"
            value={search}
            onChange={e => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <select className="input w-40" value={priority} onChange={e => { setPriority(e.target.value); setPage(1) }}>
          <option value="">All priorities</option>
          {['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'].map(p => <option key={p}>{p}</option>)}
        </select>
        <select className="input w-44" value={category} onChange={e => { setCategory(e.target.value); setPage(1) }}>
          <option value="">All categories</option>
          {['Professional', 'Academic', 'Internship', 'Job Opportunity', 'Meeting', 'Personal',
            'Financial', 'Customer Support', 'Promotional', 'Newsletter', 'Notification',
            'Suspicious', 'Other'].map(c => <option key={c}>{c}</option>)}
        </select>
        <select className="input w-44" value={status} onChange={e => { setStatus(e.target.value); setPage(1) }}>
          <option value="">All statuses</option>
          {['RECEIVED', 'PROCESSING', 'CLASSIFIED', 'DRAFT_GENERATED', 'PENDING_APPROVAL',
            'APPROVED', 'SENT', 'REJECTED', 'FAILED'].map(s => <option key={s}>{s.replace(/_/g, ' ')}</option>)}
        </select>
      </div>

      <div className="card divide-y divide-ink-800">
        {isLoading && <div className="p-6 text-sm text-ink-400">Loading…</div>}
        {!isLoading && (data?.items ?? []).length === 0 && (
          <div className="p-6 text-sm text-ink-400">
            No emails yet. Connect Gmail in Settings, then run the n8n monitor workflow or click "Sync Gmail".
          </div>
        )}
        {(data?.items ?? []).map(e => (
          <button
            key={e.id}
            onClick={() => nav(`/emails/${e.id}`)}
            className="w-full text-left px-4 py-3.5 flex items-center gap-4 hover:bg-ink-800/40 transition-colors"
          >
            <div className="w-9 h-9 rounded-full bg-ink-800 flex items-center justify-center text-xs font-semibold text-ink-300 shrink-0">
              {(e.sender_name || e.sender).slice(0, 2).toUpperCase()}
            </div>
            <div className="min-w-0 flex-1">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium truncate">{e.sender_name || e.sender}</span>
                <span className="text-xs text-ink-500 shrink-0">{timeAgo(e.received_at)}</span>
              </div>
              <div className="text-sm truncate">{e.subject}</div>
              <div className="text-xs text-ink-500 truncate">{e.preview}</div>
            </div>
            <div className="hidden md:flex items-center gap-2 shrink-0">
              <CategoryBadge category={e.classification?.category} />
              <PriorityBadge priority={e.classification?.priority} />
              <StatusBadge status={e.status} />
            </div>
          </button>
        ))}
      </div>

      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between mt-4 text-sm text-ink-400">
          <span>{data.total} emails — page {data.page}</span>
          <div className="flex gap-2">
            <button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Prev</button>
            <button className="btn-ghost" disabled={page * data.page_size >= data.total} onClick={() => setPage(p => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  )
}
