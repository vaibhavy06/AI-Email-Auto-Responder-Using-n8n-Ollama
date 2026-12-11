import type {
  ApprovalItem, DraftItem, EmailItem, OverviewStats, Paged, Settings, SystemStatus,
} from '../types'

const BASE = import.meta.env.VITE_API_URL ?? ''

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  })
  if (!res.ok) {
    const body = await res.json().catch(() => ({}))
    throw new Error(body.error || body.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export const api = {
  // emails
  emails: (params: Record<string, string | number | undefined> = {}) => {
    const q = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '') as [string, string][]
    ).toString()
    return req<Paged<EmailItem>>(`/api/emails${q ? `?${q}` : ''}`)
  },
  email: (id: number) => req<EmailItem>(`/api/emails/${id}`),
  emailThread: (id: number) => req<{ thread: EmailItem[] }>(`/api/emails/${id}/thread`),
  syncEmails: () => req<{ ingested: number; email_ids: number[] }>('/api/emails/sync', { method: 'POST' }),
  classifyEmail: (id: number) =>
    req<{ category: string; intent: string; priority: string; confidence: number }>(
      `/api/emails/${id}/classify`, { method: 'POST' }),

  // drafts
  drafts: (params: Record<string, string | number | undefined> = {}) => {
    const q = new URLSearchParams(
      Object.entries(params).filter(([, v]) => v !== undefined && v !== '') as [string, string][]
    ).toString()
    return req<Paged<DraftItem>>(`/api/drafts${q ? `?${q}` : ''}`)
  },
  draft: (id: number) => req<DraftItem>(`/api/drafts/${id}`),
  generateDraft: (emailId: number, tone?: string) =>
    req<DraftItem>('/api/drafts/generate', {
      method: 'POST', body: JSON.stringify({ email_id: emailId, tone }),
    }),
  updateDraft: (id: number, data: { subject?: string; body?: string; tone?: string }) =>
    req<DraftItem>(`/api/drafts/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  regenerateDraft: (id: number) =>
    req<DraftItem>(`/api/drafts/${id}/regenerate`, { method: 'POST' }),

  // approvals
  approvals: (action = 'pending') =>
    req<Paged<ApprovalItem>>(`/api/approvals?action=${action}`),
  approve: (draftId: number, edited?: { body?: string; subject?: string }) =>
    req<ApprovalItem>(`/api/approvals/${draftId}/approve`, {
      method: 'POST', body: JSON.stringify({ action: 'approve', ...edited }),
    }),
  reject: (draftId: number) =>
    req<ApprovalItem>(`/api/approvals/${draftId}/reject`, { method: 'POST' }),
  sendDraft: (draftId: number, sendToken: string) =>
    req<{ sent: boolean; external_message_id?: string }>(`/api/approvals/${draftId}/send`, {
      method: 'POST', body: JSON.stringify({ send_token: sendToken }),
    }),

  // analytics / system / settings
  overview: () => req<OverviewStats>('/api/analytics/overview'),
  categories: () => req<{ categories: { name: string; count: number }[] }>('/api/analytics/categories'),
  activity: (days = 14) =>
    req<{ activity: { date: string; count: number }[] }>(`/api/analytics/activity?days=${days}`),
  systemStatus: () => req<SystemStatus>('/api/system/status'),
  settings: () => req<Settings>('/api/settings'),
  updateSettings: (data: Partial<Settings>) =>
    req<Settings>('/api/settings', { method: 'PUT', body: JSON.stringify(data) }),
  authStatus: () =>
    req<{ connected: boolean; email: string | null }>('/api/auth/status'),
  gmailConnect: () =>
    req<{ auth_url: string }>('/api/auth/google/connect'),
  disconnect: () => req<{ disconnected: boolean }>('/api/auth/disconnect', { method: 'POST' }),
}
