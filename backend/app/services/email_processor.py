import logging
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import (
    AuditLog, Draft, DraftStatus, Email, EmailAccount, EmailClassification,
    EmailStatus, EmailThread, User, UserSettings, WorkflowExecution,
)
from app.schemas import EmailIn
from app.services.approval_service import ApprovalService
from app.services.classification_service import ClassificationService
from app.services.memory_service import MemoryService
from app.services.ollama_service import OllamaService
from app.services.response_generator import ResponseGenerator
from app.services.validation_service import ValidationService

logger = logging.getLogger(__name__)


class EmailProcessor:
    """Full ingestion → classify → draft → queue pipeline. Idempotent."""

    def __init__(self, db: Session, ollama: OllamaService | None = None):
        self.db = db
        self.ollama = ollama or OllamaService()

    def _default_user_settings(self, user_id: int) -> UserSettings:
        s = self.db.query(UserSettings).filter(UserSettings.user_id == user_id).first()
        if s:
            return s
        s = UserSettings(user_id=user_id)
        self.db.add(s)
        self.db.flush()
        return s

    async def ingest(self, payload: EmailIn, account: EmailAccount,
                     run_ai: bool = True) -> Email:
        """Insert email idempotently, then run the AI pipeline."""
        # Deduplication: unique (account_id, external_message_id)
        existing = (
            self.db.query(Email)
            .filter(Email.account_id == account.id,
                    Email.external_message_id == payload.external_message_id)
            .first()
        )
        if existing:
            logger.info("Duplicate email %s skipped", payload.external_message_id)
            return existing

        thread = None
        if payload.thread_id:
            thread = (
                self.db.query(EmailThread)
                .filter(EmailThread.account_id == account.id,
                        EmailThread.external_thread_id == payload.thread_id)
                .first()
            )
            if thread is None:
                thread = EmailThread(
                    account_id=account.id,
                    external_thread_id=payload.thread_id,
                    subject=payload.subject,
                )
                self.db.add(thread)
                self.db.flush()

        received_at = payload.received_at
        try:
            received_dt = datetime.fromisoformat(received_at.replace("Z", "+00:00")) if received_at else datetime.now(timezone.utc)
        except ValueError:
            received_dt = datetime.now(timezone.utc)

        email = Email(
            account_id=account.id,
            thread_id=thread.id if thread else None,
            external_message_id=payload.external_message_id,
            external_thread_id=payload.thread_id,
            sender=payload.sender,
            sender_name=payload.sender_name,
            recipient=payload.recipient,
            subject=payload.subject,
            body_text=payload.body,
            body_html=payload.body_html,
            received_at=received_dt,
            has_attachments=payload.has_attachments,
            in_reply_to=payload.in_reply_to,
            labels=str(payload.labels),
            status=EmailStatus.RECEIVED,
        )
        self.db.add(email)
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            return self.db.query(Email).filter(
                Email.account_id == account.id,
                Email.external_message_id == payload.external_message_id,
            ).first()
        self.db.refresh(email)

        self.db.add(AuditLog(actor="n8n", action="email.ingested",
                             entity_type="email", entity_id=email.id,
                             detail=f"from={payload.sender} subject={payload.subject[:80]}"))
        self.db.commit()

        if run_ai:
            await self._run_pipeline(email)
        return email

    async def _run_pipeline(self, email: Email) -> None:
        wf = WorkflowExecution(workflow_name="email_pipeline", status="running", email_id=email.id)
        self.db.add(wf)
        self.db.commit()
        try:
            email.status = EmailStatus.PROCESSING
            self.db.commit()

            # 1. Classify
            cls = await ClassificationService(self.db, self.ollama).classify(email)

            # 2. Store in semantic memory (best-effort)
            memory = MemoryService(self.db, self.ollama)
            await memory.store_email(email.id, email.sender, email.subject, email.body_text or "")

            # 3. Generate draft only if a reply is warranted
            if not cls.requires_reply:
                email.status = EmailStatus.CLASSIFIED
                self.db.commit()
                wf.status = "success"
                wf.finished_at = datetime.now(timezone.utc)
                self.db.commit()
                return

            draft = await self._generate_draft(email)
            self.db.refresh(email)

            wf.status = "success"
            wf.finished_at = datetime.now(timezone.utc)
            self.db.commit()
        except Exception as e:
            logger.exception("Pipeline failed for email %s", email.id)
            email.status = EmailStatus.FAILED
            email.error = str(e)[:1000]
            wf.status = "failed"
            wf.detail = str(e)[:1000]
            wf.finished_at = datetime.now(timezone.utc)
            self.db.add(AuditLog(actor="system", action="pipeline.failed",
                                 entity_type="email", entity_id=email.id, detail=str(e)[:500]))
            self.db.commit()

    async def _generate_draft(self, email: Email) -> Draft:
        user = self.db.query(User).first()
        settings = self._default_user_settings(user.id) if user else None

        body, latency = await ResponseGenerator(self.db, self.ollama).generate(
            email, user_settings=settings)

        cls = email.classification
        validation = await ValidationService(self.db, self.ollama).validate(
            email, body, cls.category if cls else None, settings)

        # Determine queue status based on approval mode
        draft_status = DraftStatus.PENDING
        email_status = EmailStatus.PENDING_APPROVAL
        if settings and settings.approval_mode == "draft_only":
            draft_status = DraftStatus.PENDING
            email_status = EmailStatus.DRAFT_GENERATED

        existing_draft = email.draft
        if existing_draft:
            existing_draft.body = body
            existing_draft.tone = settings.default_tone if settings else "Professional"
            existing_draft.model = self.ollama.model
            existing_draft.validation_result = validation.model_dump_json()
            draft = existing_draft
        else:
            draft = Draft(
                email_id=email.id,
                user_id=user.id if user else 1,
                subject=email.subject,
                body=body,
                tone=settings.default_tone if settings else "Professional",
                status=draft_status,
                model=self.ollama.model,
                validation_result=validation.model_dump_json(),
            )
            self.db.add(draft)
            self.db.flush()
            ApprovalService(self.db).create_pending(draft.id, user.id if user else 1)

        email.status = email_status
        self.db.commit()
        self.db.refresh(draft)
        return draft

    async def reclassify(self, email: Email) -> EmailClassification:
        existing = email.classification
        if existing:
            self.db.delete(existing)
            self.db.commit()
        return await ClassificationService(self.db, self.ollama).classify(email)
