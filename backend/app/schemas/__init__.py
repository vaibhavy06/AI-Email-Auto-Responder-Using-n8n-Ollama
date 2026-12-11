from pydantic import BaseModel, Field


class EmailIn(BaseModel):
    """Normalized inbound email payload sent by n8n / Gmail ingestion."""

    external_message_id: str
    thread_id: str | None = None
    sender: str
    sender_name: str | None = None
    recipient: str
    subject: str = ""
    body: str = ""
    body_html: str | None = None
    received_at: str | None = None
    in_reply_to: str | None = None
    labels: list[str] = Field(default_factory=list)
    has_attachments: bool = False
    account_email: str | None = None  # which connected account this belongs to


class ClassificationResult(BaseModel):
    category: str
    intent: str
    priority: str  # CRITICAL|HIGH|MEDIUM|LOW
    urgency: str
    sentiment: str
    requires_reply: bool = False
    requires_action: bool = False
    contains_deadline: bool = False
    contains_meeting_request: bool = False
    contains_sensitive_info: bool = False
    requires_human_review: bool = False
    confidence: float = 0.0
    reason: str = ""


class ValidationResult(BaseModel):
    valid: bool
    requires_review: bool = True
    issues: list[str] = Field(default_factory=list)
    reason: str = ""


class DraftGenerateRequest(BaseModel):
    email_id: int | None = None
    draft_id: int | None = None
    tone: str | None = None
    length: str | None = None


class DraftUpdate(BaseModel):
    subject: str | None = None
    body: str | None = None
    tone: str | None = None


class ApprovalAction(BaseModel):
    action: str  # approve|reject
    edited_body: str | None = None
    edited_subject: str | None = None


class SendRequest(BaseModel):
    send_token: str


class SettingsUpdate(BaseModel):
    name: str | None = None
    preferred_greeting: str | None = None
    signature: str | None = None
    designation: str | None = None
    organization: str | None = None
    language: str | None = None
    default_tone: str | None = None
    default_response_length: str | None = None
    communication_style: str | None = None
    approval_mode: str | None = None
    auto_reply_enabled: bool | None = None
    memory_enabled: bool | None = None
    notifications_enabled: bool | None = None
    ollama_model: str | None = None
    kill_switch: bool | None = None
