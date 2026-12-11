export interface Classification {
  category: string
  intent: string
  priority: string
  urgency: string
  sentiment: string
  requires_reply: boolean
  requires_action: boolean
  contains_deadline: boolean
  contains_meeting_request: boolean
  contains_sensitive_info: boolean
  requires_human_review: boolean
  confidence: number | null
  reason: string | null
  model?: string | null
  latency_ms?: number | null
}

export interface EmailItem {
  id: number
  external_message_id: string
  thread_id: string | null
  sender: string
  sender_name: string | null
  recipient: string
  subject: string
  received_at: string | null
  has_attachments: boolean
  labels: string | null
  status: string
  requires_reply: boolean | null
  preview: string
  body_text?: string | null
  body_html?: string | null
  classification: Classification | null
  draft_id: number | null
}

export interface DraftItem {
  id: number
  email_id: number
  subject: string
  body: string
  tone: string
  status: string
  model: string | null
  validation_result: string | null
  created_at: string | null
  updated_at: string | null
  email: {
    id: number
    sender: string
    sender_name: string | null
    subject: string
    preview: string
    received_at: string | null
    body?: string | null
  } | null
  classification: {
    category: string | null
    intent: string | null
    priority: string | null
    confidence: number | null
  } | null
  approval: { action: string; send_token: string | null } | null
}

export interface ApprovalItem {
  id: number
  draft_id: number
  action: string
  decided_at: string | null
  draft: DraftItem & { email: { body?: string | null } }
}

export interface OverviewStats {
  total_emails: number
  unprocessed: number
  requires_reply: number
  drafts: number
  pending_approvals: number
  approved: number
  rejected: number
  sent: number
  failed: number
}

export interface SystemStatus {
  backend: string
  database: string
  ollama: {
    available: boolean
    base_url: string
    model: string
    models_installed: string[]
    error?: string
  }
  approval_mode: string
  kill_switch: boolean
  failed_workflows: number
  version: string
}

export interface Settings {
  name: string | null
  preferred_greeting: string
  signature: string | null
  designation: string | null
  organization: string | null
  language: string
  default_tone: string
  default_response_length: string
  communication_style: string | null
  approval_mode: string
  auto_reply_enabled: boolean
  memory_enabled: boolean
  notifications_enabled: boolean
  ollama_model: string
  kill_switch: boolean
}

export interface Paged<T> {
  total: number
  page: number
  page_size: number
  items: T[]
}
