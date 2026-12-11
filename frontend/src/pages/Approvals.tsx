import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { PageHeader, PriorityBadge, CategoryBadge, StatusBadge } from '../components/bits'
import { Check, X, Send, Pencil } from 'lucide-react'

export default function Approvals() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState('pending')
  const [editingId, setEditingId] = useState<number | null>(null)
  const [editBody, setEditBody] = useState('')

  const { data, isLoading } = useQuery({
    queryKey: ['approvals', filter],
    queryFn: () => api.approvals(filter),
  })

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ['approvals'] })
    qc.invalidateQueries({ queryKey: ['overview'] })
    qc.invalidateQueries({ queryKey: ['drafts'] })
  }

  const approve = async (draftId: number, body?: string) => {
    await api.approve(draftId, body ? { body } : undefined)
    refresh()
  }
  const reject = async (draftId: number) => {
    await api.reject(draftId)
    refresh()
  }
  const sendNow = async (draftId: number, token: string) => {
    await api.sendDraft(draftId, token)
    refresh()
  }

  return (
    <div>
      <PageHeader title="Approval Queue" subtitle="Review AI drafts before anything is sent." />

      <div className="flex gap-2 mb-4">
        {['pending', 'approved', 'rejected', 'all'].map(f => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`btn-ghost capitalize ${filter === f ? 'bg-accent-600/20 text-accent-300' : ''}`}
          >
            {f}
          </button>
        ))}
      </div>

      {isLoading && <div className="text-ink-400">Loading…</div>}
      <div className="space-y-4">
        {(data?.items ?? []).map(a => {
          const d = a.draft
          const cls = d.classification
          const isEditing = editingId === d.id
          return (
            <div key={a.id} className="card p-5">
              <div className="flex items-start justify-between gap-4 mb-3 flex-wrap">
                <div className="min-w-0">
                  <div className="font-medium">{d.email?.subject ?? d.subject}</div>
                  <div className="text-sm text-ink-400">
                    From: {d.email?.sender_name ? `${d.email.sender_name} <${d.email.sender}>` : d.email?.sender}
                  </div>
                </div>
                <div className="flex items-center gap-2 flex-wrap">
                  <CategoryBadge category={cls?.category} />
                  <PriorityBadge priority={cls?.priority} />
                  <StatusBadge status={d.status} />
                </div>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <div className="text-xs uppercase tracking-wide text-ink-500 mb-1.5">Original email</div>
                  <div className="bg-ink-800/50 rounded-lg p-3 text-sm text-ink-300 whitespace-pre-wrap max-h-64 overflow-y-auto">
                    {d.email?.body || '(no body)'}
                  </div>
                </div>
                <div>
                  <div className="text-xs uppercase tracking-wide text-ink-500 mb-1.5">
                    AI draft {d.model ? <span className="normal-case text-ink-600">· {d.model}</span> : null}
                  </div>
                  {isEditing ? (
                    <textarea
                      className="input min-h-48 text-sm font-mono"
                      value={editBody}
                      onChange={e => setEditBody(e.target.value)}
                    />
                  ) : (
                    <div className="bg-ink-800/50 rounded-lg p-3 text-sm text-ink-200 whitespace-pre-wrap max-h-64 overflow-y-auto">
                      {d.body}
                    </div>
                  )}
                </div>
              </div>

              {d.validation_result && (() => {
                try {
                  const v = JSON.parse(d.validation_result)
                  return v.issues?.length ? (
                    <div className="mt-3 text-xs text-amber-400 bg-amber-500/10 rounded-lg px-3 py-2">
                      Validation notes: {v.issues.join('; ')}
                    </div>
                  ) : null
                } catch { return null }
              })()}

              <div className="mt-4 flex flex-wrap gap-2">
                {a.action === 'pending' && d.status !== 'SENT' && d.status !== 'REJECTED' && (
                  <>
                    <button className="btn-success" onClick={() => approve(d.id, isEditing ? editBody : undefined)}>
                      <Check className="w-4 h-4" /> Approve{isEditing ? ' edited' : ''}
                    </button>
                    <button className="btn-danger" onClick={() => reject(d.id)}>
                      <X className="w-4 h-4" /> Reject
                    </button>
                  </>
                )}
                {a.action === 'approved' && d.status === 'APPROVED' && a.draft?.approval?.send_token && (
                  <button className="btn-primary" onClick={() => sendNow(d.id, a.draft.approval!.send_token!)}>
                    <Send className="w-4 h-4" /> Send now
                  </button>
                )}
                {d.status !== 'SENT' && d.status !== 'REJECTED' && (
                  <button
                    className="btn-ghost"
                    onClick={() => { setEditingId(isEditing ? null : d.id); setEditBody(d.body) }}
                  >
                    <Pencil className="w-4 h-4" /> {isEditing ? 'Done editing' : 'Edit'}
                  </button>
                )}
                {isEditing && a.action === 'pending' && (
                  <button className="btn-primary" onClick={() => approve(d.id, editBody)}>Save & approve</button>
                )}
              </div>
            </div>
          )
        })}
        {!isLoading && (data?.items ?? []).length === 0 && (
          <div className="card p-8 text-center text-sm text-ink-500">
            No {filter === 'all' ? '' : filter} approvals.
          </div>
        )}
      </div>
    </div>
  )
}
