import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { PageHeader, StatusBadge, timeAgo } from '../components/bits'

export default function Drafts() {
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const qc = useQueryClient()
  const { data, isLoading } = useQuery({
    queryKey: ['drafts', status, page],
    queryFn: () => api.drafts({ status, page, page_size: 20 }),
  })

  return (
    <div>
      <PageHeader title="AI Drafts" subtitle="All generated responses and their status." />
      <div className="flex gap-2 mb-4">
        <select className="input w-48" value={status} onChange={e => { setStatus(e.target.value); setPage(1) }}>
          <option value="">All statuses</option>
          {['PENDING', 'APPROVED', 'SENT', 'REJECTED', 'FAILED'].map(s => <option key={s}>{s}</option>)}
        </select>
      </div>
      <div className="card divide-y divide-ink-800">
        {isLoading && <div className="p-6 text-sm text-ink-400">Loading…</div>}
        {!isLoading && (data?.items ?? []).length === 0 && (
          <div className="p-6 text-sm text-ink-400">No drafts yet.</div>
        )}
        {(data?.items ?? []).map(d => (
          <div key={d.id} className="px-4 py-3.5">
            <div className="flex items-center gap-3">
              <div className="min-w-0 flex-1">
                <div className="text-sm font-medium truncate">{d.subject}</div>
                <div className="text-xs text-ink-500">
                  {d.email?.sender} · {timeAgo(d.created_at)} · tone: {d.tone}
                </div>
              </div>
              <StatusBadge status={d.status} />
            </div>
            <div className="mt-2 text-sm text-ink-400 line-clamp-2 whitespace-pre-wrap">{d.body}</div>
          </div>
        ))}
      </div>
      {data && data.total > data.page_size && (
        <div className="flex items-center justify-between mt-4 text-sm text-ink-400">
          <span>{data.total} drafts — page {data.page}</span>
          <div className="flex gap-2">
            <button className="btn-ghost" disabled={page <= 1} onClick={() => setPage(p => p - 1)}>Prev</button>
            <button className="btn-ghost" disabled={page * data.page_size >= data.total} onClick={() => setPage(p => p + 1)}>Next</button>
          </div>
        </div>
      )}
    </div>
  )
}
