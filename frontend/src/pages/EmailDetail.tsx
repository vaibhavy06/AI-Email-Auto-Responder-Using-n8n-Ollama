import { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { useParams, useNavigate } from 'react-router-dom'
import { api } from '../services/api'
import { PageHeader, PriorityBadge, CategoryBadge, StatusBadge, timeAgo } from '../components/bits'
import { ArrowLeft, Sparkles, RefreshCw, Check, X } from 'lucide-react'

const TONES = ['Professional', 'Formal', 'Friendly', 'Concise', 'Detailed', 'Academic', 'Casual', 'Apologetic', 'Persuasive']

export default function EmailDetail() {
  const { id } = useParams()
  const nav = useNavigate()
  const qc = useQueryClient()
  const emailId = Number(id)
  const [tone, setTone] = useState('')
  const [editing, setEditing] = useState(false)
  const [draftBody, setDraftBody] = useState('')

  const { data: email } = useQuery({ queryKey: ['email', emailId], queryFn: () => api.email(emailId) })
  const { data: thread } = useQuery({ queryKey: ['thread', emailId], queryFn: () => api.emailThread(emailId) })
  const { data: draft } = useQuery({
    queryKey: ['draft', email?.draft_id],
    queryFn: () => api.draft(email!.draft_id!),
    enabled: !!email?.draft_id,
  })

  const invalidate = () => {
    qc.invalidateQueries({ queryKey: ['email', emailId] })
    qc.invalidateQueries({ queryKey: ['thread', emailId] })
    qc.invalidateQueries({ queryKey: ['draft'] })
    qc.invalidateQueries({ queryKey: ['emails'] })
  }

  const generate = async () => {
    const d = await api.generateDraft(emailId, tone || undefined)
    setDraftBody(d.body)
    invalidate()
  }
  const regenerate = async () => {
    if (draft) { await api.regenerateDraft(draft.id); invalidate() }
  }
  const saveDraft = async () => {
    if (draft) { await api.updateDraft(draft.id, { body: draftBody }); setEditing(false); invalidate() }
  }
  const approve = async () => {
    if (draft) { await api.approve(draft.id, editing ? { body: draftBody } : undefined); invalidate() }
  }
  const reject = async () => {
    if (draft) { await api.reject(draft.id); invalidate() }
  }

  if (!email) return <div className="text-ink-400">Loading…</div>
  const cls = email.classification

  return (
    <div>
      <button onClick={() => nav('/inbox')} className="btn-ghost mb-4"><ArrowLeft className="w-4 h-4" /> Back to inbox</button>
      <PageHeader title={email.subject} subtitle={`${email.sender_name || email.sender} · ${timeAgo(email.received_at)}`} />

      <div className="grid lg:grid-cols-3 gap-4">
        {/* Original email + thread */}
        <div className="lg:col-span-2 space-y-4">
          <div className="card p-5">
            <div className="flex items-center gap-2 mb-3 flex-wrap">
              <StatusBadge status={email.status} />
              <CategoryBadge category={cls?.category} />
              <PriorityBadge priority={cls?.priority} />
              {cls?.confidence != null && (
                <span className="text-xs text-ink-500">confidence {(cls.confidence * 100).toFixed(0)}%</span>
              )}
            </div>
            <div className="text-sm text-ink-300 whitespace-pre-wrap">{email.body_text || '(no text body)'}</div>
          </div>

          {thread && thread.thread.length > 1 && (
            <div className="card p-5">
              <h3 className="text-sm font-semibold mb-3">Thread ({thread.thread.length} messages)</h3>
              <div className="space-y-3">
                {thread.thread.map(m => (
                  <div key={m.id} className="border-l-2 border-ink-700 pl-3">
                    <div className="text-xs text-ink-500">{m.sender_name || m.sender} · {timeAgo(m.received_at)}</div>
                    <div className="text-sm text-ink-300 line-clamp-3 whitespace-pre-wrap">{m.body_text}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* AI panel */}
        <div className="space-y-4">
          <div className="card p-5">
            <h3 className="text-sm font-semibold mb-3">AI Classification</h3>
            {cls ? (
              <dl className="space-y-2 text-sm">
                {[
                  ['Intent', cls.intent], ['Urgency', cls.urgency], ['Sentiment', cls.sentiment],
                  ['Requires reply', cls.requires_reply ? 'Yes' : 'No'],
                  ['Requires action', cls.requires_action ? 'Yes' : 'No'],
                  ['Deadline', cls.contains_deadline ? 'Yes' : 'No'],
                  ['Meeting request', cls.contains_meeting_request ? 'Yes' : 'No'],
                  ['Sensitive info', cls.contains_sensitive_info ? 'Yes' : 'No'],
                  ['Human review', cls.requires_human_review ? 'Yes' : 'No'],
                ].map(([k, v]) => (
                  <div key={k} className="flex justify-between gap-2">
                    <dt className="text-ink-500">{k}</dt>
                    <dd className="text-ink-200 text-right">{v}</dd>
                  </div>
                ))}
                {cls.reason && <p className="text-xs text-ink-500 pt-2 border-t border-ink-800">{cls.reason}</p>}
              </dl>
            ) : (
              <p className="text-sm text-ink-500">Not classified yet.</p>
            )}
          </div>

          <div className="card p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold flex items-center gap-2"><Sparkles className="w-4 h-4 text-accent-400" /> AI Draft</h3>
              {draft && <StatusBadge status={draft.status} />}
            </div>

            {!draft && (
              <div className="space-y-3">
                <select className="input" value={tone} onChange={e => setTone(e.target.value)}>
                  <option value="">Default tone</option>
                  {TONES.map(t => <option key={t}>{t}</option>)}
                </select>
                <button className="btn-primary w-full justify-center" onClick={generate}>
                  <Sparkles className="w-4 h-4" /> Generate response
                </button>
              </div>
            )}

            {draft && (
              <div className="space-y-3">
                <div className="text-xs text-ink-500">
                  Model: {draft.model ?? '—'} · Tone: {draft.tone}
                </div>
                {editing ? (
                  <textarea
                    className="input min-h-48 font-mono text-xs"
                    value={draftBody}
                    onChange={e => setDraftBody(e.target.value)}
                  />
                ) : (
                  <div className="text-sm text-ink-200 whitespace-pre-wrap bg-ink-800/50 rounded-lg p-3 max-h-72 overflow-y-auto">
                    {draft.body}
                  </div>
                )}
                {draft.validation_result && (() => {
                  try {
                    const v = JSON.parse(draft.validation_result)
                    return v.issues?.length ? (
                      <div className="text-xs text-amber-400 bg-amber-500/10 rounded-lg p-2">
                        Validation: {v.issues.join('; ')}
                      </div>
                    ) : null
                  } catch { return null }
                })()}
                <div className="flex flex-wrap gap-2">
                  {draft.status === 'PENDING' || draft.status === 'APPROVED' ? (
                    <>
                      <button className="btn-success" onClick={approve}><Check className="w-4 h-4" /> Approve</button>
                      <button className="btn-danger" onClick={reject}><X className="w-4 h-4" /> Reject</button>
                    </>
                  ) : null}
                  <button className="btn-ghost" onClick={() => { setEditing(!editing); setDraftBody(draft.body) }}>
                    {editing ? 'Cancel edit' : 'Edit'}
                  </button>
                  {editing && <button className="btn-primary" onClick={saveDraft}>Save</button>}
                  <button className="btn-ghost" onClick={regenerate}><RefreshCw className="w-4 h-4" /> Regenerate</button>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
