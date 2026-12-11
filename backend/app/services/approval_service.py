import logging
import secrets
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.exceptions import DraftStateError
from app.core.security import new_send_token
from app.models import (
    Approval, AuditLog, Draft, DraftStatus, Email, EmailStatus, SentEmail, UserSettings,
)
from app.services.gmail_service import GmailService
from app.services.ollama_service import OllamaService

logger = logging.getLogger(__name__)
settings = get_settings()

# Categories that must NEVER be auto-sent even in controlled_auto mode.
NEVER_AUTO_SEND = {
    "legal", "financial", "job opportunity", "customer support", "suspicious",
    "academic", "internship", "complaint", "meeting",
}


class ApprovalService:
    def __init__(self, db: Session):
        self.db = db

    def create_pending(self, draft_id: int, user_id: int) -> Approval:
        approval = Approval(draft_id=draft_id, user_id=user_id, action="pending")
        self.db.add(approval)
        self.db.commit()
        return approval

    def get_or_create(self, draft: Draft, user_id: int) -> Approval:
        if draft.approval:
            return draft.approval
        return self.create_pending(draft.id, user_id)

    # ── Approve / reject ───────────────────────────────────────────────
    def approve(self, draft_id: int, user_id: int,
                edited_body: str | None = None, edited_subject: str | None = None) -> Approval:
        draft = self.db.query(Draft).filter(Draft.id == draft_id).first()
        if not draft:
            raise DraftStateError("Draft not found")
        if draft.status == DraftStatus.SENT:
            raise DraftStateError("Draft already sent")
        approval = self.get_or_create(draft, user_id)
        if approval.action == "approved" and draft.status == DraftStatus.SENT:
            raise DraftStateError("Already approved and sent")

        if edited_body:
            draft.body = edited_body
        if edited_subject:
            draft.subject = edited_subject
        approval.action = "approved"
        approval.decided_at = datetime.now(timezone.utc)
        approval.send_token = new_send_token()
        approval.send_token_used = False
        draft.status = DraftStatus.APPROVED
        if draft.email:
            draft.email.status = EmailStatus.APPROVED
        self.db.add(AuditLog(user_id=user_id, actor="user", action="draft.approved",
                             entity_type="draft", entity_id=draft_id))
        self.db.commit()
        return approval

    def reject(self, draft_id: int, user_id: int) -> Approval:
        draft = self.db.query(Draft).filter(Draft.id == draft_id).first()
        if not draft:
            raise DraftStateError("Draft not found")
        if draft.status == DraftStatus.SENT:
            raise DraftStateError("Draft already sent")
        approval = self.get_or_create(draft, user_id)
        approval.action = "rejected"
        approval.decided_at = datetime.now(timezone.utc)
        draft.status = DraftStatus.REJECTED
        if draft.email:
            draft.email.status = EmailStatus.REJECTED
        self.db.add(AuditLog(user_id=user_id, actor="user", action="draft.rejected",
                             entity_type="draft", entity_id=draft_id))
        self.db.commit()
        return approval

    # ── Send (idempotent, single-use token) ────────────────────────────
    async def send_approved(self, draft_id: int, send_token: str,
                            account, access_token: str) -> SentEmail:
        """Send an approved draft exactly once. Uses a single-use token and
        an atomic status transition to prevent duplicate sends."""
        draft = self.db.query(Draft).filter(Draft.id == draft_id).with_for_update().first()
        if not draft:
            raise DraftStateError("Draft not found")
        approval = draft.approval
        if not approval or approval.action != "approved":
            raise DraftStateError("Draft is not approved")
        if approval.send_token_used or approval.send_token != send_token:
            raise DraftStateError("Invalid or already-used send token")
        if draft.status == DraftStatus.SENT:
            raise DraftStateError("Draft already sent")

        email: Email = draft.email
        # Guard: reject sends for emails in terminal/unsafe states
        if email.status in (EmailStatus.REJECTED, EmailStatus.SENT):
            raise DraftStateError(f"Email status {email.status} does not allow sending")

        # Atomic transition PENDING->SENDING before external call
        draft.status = DraftStatus.SENDING
        email.status = EmailStatus.SENDING
        self.db.commit()

        try:
            gmail = GmailService()
            result = await gmail.send_reply(
                access_token=access_token,
                to=email.sender,
                subject=draft.subject,
                body_text=draft.body,
                thread_id=email.external_thread_id,
                in_reply_to=email.in_reply_to,
            )
        except Exception as e:
            draft.status = DraftStatus.FAILED
            email.status = EmailStatus.FAILED
            email.error = str(e)[:1000]
            approval.send_token_used = True  # consume token; retry requires re-approval
            self.db.add(AuditLog(actor="system", action="send.failed",
                                 entity_type="draft", entity_id=draft_id, detail=str(e)[:500]))
            self.db.commit()
            raise

        # Success: consume token atomically
        approval.send_token_used = True
        draft.status = DraftStatus.SENT
        email.status = EmailStatus.SENT
        sent = SentEmail(
            draft_id=draft.id, email_id=email.id,
            external_message_id=result.get("id"),
            recipient=email.sender, status="sent",
        )
        self.db.add(sent)
        self.db.add(AuditLog(actor="n8n", action="email.sent",
                             entity_type="draft", entity_id=draft_id,
                             detail=f"to={email.sender} msg={result.get('id')}"))
        self.db.commit()
        return sent

    # ── Controlled auto-send eligibility ───────────────────────────────
    def auto_send_allowed(self, draft: Draft) -> tuple[bool, str]:
        s = settings
        if s.kill_switch:
            return False, "kill switch active"
        if not s.auto_reply_enabled:
            return False, "auto reply disabled"
        email = draft.email
        cls = email.classification if email else None
        if cls and cls.category.lower() in NEVER_AUTO_SEND:
            return False, f"category '{cls.category}' never auto-sent"
        if cls and cls.requires_human_review:
            return False, "human review required"
        if cls and cls.confidence is not None and cls.confidence < 0.85:
            return False, "confidence below auto-send threshold"
        sender = (email.sender if email else "").lower()
        if sender not in s.allowlist_set:
            return False, "sender not in allowlist"
        if cls and cls.category.lower() not in s.auto_categories_set:
            return False, "category not allowlisted for auto-send"
        # daily limit
        today = datetime.now(timezone.utc).date()
        count = (
            self.db.query(SentEmail)
            .join(Draft, SentEmail.draft_id == Draft.id)
            .filter(SentEmail.sent_at >= datetime.combine(today, datetime.min.time()))
            .count()
        )
        if count >= s.daily_auto_send_limit:
            return False, "daily auto-send limit reached"
        return True, "ok"
