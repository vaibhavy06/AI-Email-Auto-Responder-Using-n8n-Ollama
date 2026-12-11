import { useEffect, useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { api } from '../services/api'
import { PageHeader } from '../components/bits'

const TONES = ['Professional', 'Formal', 'Friendly', 'Concise', 'Detailed', 'Academic', 'Casual', 'Apologetic', 'Persuasive']
const LENGTHS = ['Short', 'Concise', 'Medium', 'Detailed']

export default function Settings() {
  const qc = useQueryClient()
  const { data: s } = useQuery({ queryKey: ['settings'], queryFn: api.settings })
  const { data: auth } = useQuery({ queryKey: ['auth'], queryFn: api.authStatus })
  const [form, setForm] = useState<Record<string, unknown>>({})

  useEffect(() => {
    if (s) setForm({ ...s })
  }, [s])

  const save = useMutation({
    mutationFn: (data: Partial<typeof form>) => api.updateSettings(data as never),
    onSuccess: () => qc.invalidateQueries({ queryKey: ['settings'] }),
  })

  const connectGmail = async () => {
    const { auth_url } = await api.gmailConnect()
    window.location.href = auth_url
  }

  const set = (k: string, v: unknown) => setForm(f => ({ ...f, [k]: v }))

  const Field = ({ label, k, textarea }: { label: string; k: string; textarea?: boolean }) => (
    <label className="block">
      <span className="text-xs text-ink-400">{label}</span>
      {textarea ? (
        <textarea className="input mt-1 min-h-20" value={String(form[k] ?? '')} onChange={e => set(k, e.target.value)} />
      ) : (
        <input className="input mt-1" value={String(form[k] ?? '')} onChange={e => set(k, e.target.value)} />
      )}
    </label>
  )

  return (
    <div className="max-w-3xl">
      <PageHeader title="Settings" subtitle="Personalization, automation mode, and integrations." />

      <div className="card p-5 mb-4">
        <h2 className="text-sm font-semibold mb-3">Gmail account</h2>
        {auth?.connected ? (
          <div className="flex items-center justify-between">
            <div>
              <div className="text-sm">{auth.email}</div>
              <div className="text-xs text-emerald-400">Connected</div>
            </div>
            <button className="btn-ghost" onClick={() => api.disconnect?.()}>Disconnect</button>
          </div>
        ) : (
          <button className="btn-primary" onClick={connectGmail}>Connect Gmail (OAuth)</button>
        )}
        {!auth?.connected && (
          <p className="text-xs text-ink-500 mt-2">
            Requires GOOGLE_CLIENT_ID / GOOGLE_CLIENT_SECRET in .env — see docs/gmail_setup.md.
          </p>
        )}
      </div>

      <div className="card p-5 mb-4">
        <h2 className="text-sm font-semibold mb-4">Personalization</h2>
        <div className="grid md:grid-cols-2 gap-4">
          <Field label="Your name" k="name" />
          <Field label="Preferred greeting" k="preferred_greeting" />
          <Field label="Designation" k="designation" />
          <Field label="Organization" k="organization" />
          <Field label="Language" k="language" />
          <Field label="Signature" k="signature" textarea />
        </div>
      </div>

      <div className="card p-5 mb-4">
        <h2 className="text-sm font-semibold mb-4">AI behavior</h2>
        <div className="grid md:grid-cols-2 gap-4">
          <label className="block">
            <span className="text-xs text-ink-400">Default tone</span>
            <select className="input mt-1" value={String(form.default_tone ?? '')} onChange={e => set('default_tone', e.target.value)}>
              {TONES.map(t => <option key={t}>{t}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="text-xs text-ink-400">Response length</span>
            <select className="input mt-1" value={String(form.default_response_length ?? '')} onChange={e => set('default_response_length', e.target.value)}>
              {LENGTHS.map(l => <option key={l}>{l}</option>)}
            </select>
          </label>
          <label className="block">
            <span className="text-xs text-ink-400">Approval mode</span>
            <select className="input mt-1" value={String(form.approval_mode ?? '')} onChange={e => set('approval_mode', e.target.value)}>
              <option value="draft_only">Draft only</option>
              <option value="approval_required">Approval required (recommended)</option>
              <option value="controlled_auto">Controlled automation</option>
            </select>
          </label>
        </div>
        <div className="mt-4 space-y-2">
          {[
            ['auto_reply_enabled', 'Allow restricted auto-replies (controlled mode only)'],
            ['memory_enabled', 'Semantic memory (RAG)'],
            ['notifications_enabled', 'Notifications'],
          ].map(([k, label]) => (
            <label key={k} className="flex items-center gap-2 text-sm text-ink-300">
              <input
                type="checkbox"
                checked={Boolean(form[k])}
                onChange={e => set(k, e.target.checked)}
                className="accent-accent-500"
              />
              {label}
            </label>
          ))}
        </div>
        <p className="text-xs text-ink-500 mt-3">
          Auto-reply requires sender/category allowlists, confidence ≥ 0.85, daily limits, and the kill switch off.
          Legal, financial, job-decision, complaint, and suspicious mail is never auto-sent.
        </p>
      </div>

      <button className="btn-primary" onClick={() => save.mutate(form)} disabled={save.isPending}>
        {save.isPending ? 'Saving…' : 'Save settings'}
      </button>
      {save.isSuccess && <span className="text-sm text-emerald-400 ml-3">Saved.</span>}
      {save.isError && <span className="text-sm text-red-400 ml-3">{(save.error as Error).message}</span>}
    </div>
  )
}
