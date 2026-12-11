import enum
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, Enum, Float, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.session import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class EmailStatus(str, enum.Enum):
    RECEIVED = "RECEIVED"
    PROCESSING = "PROCESSING"
    CLASSIFIED = "CLASSIFIED"
    DRAFT_GENERATED = "DRAFT_GENERATED"
    PENDING_APPROVAL = "PENDING_APPROVAL"
    APPROVED = "APPROVED"
    SENDING = "SENDING"
    SENT = "SENT"
    REJECTED = "REJECTED"
    FAILED = "FAILED"


# Allowed forward transitions; anything else is rejected.
ALLOWED_TRANSITIONS: dict[EmailStatus, set[EmailStatus]] = {
    EmailStatus.RECEIVED: {EmailStatus.PROCESSING, EmailStatus.FAILED},
    EmailStatus.PROCESSING: {EmailStatus.CLASSIFIED, EmailStatus.FAILED},
    EmailStatus.CLASSIFIED: {EmailStatus.DRAFT_GENERATED, EmailStatus.FAILED, EmailStatus.REJECTED},
    EmailStatus.DRAFT_GENERATED: {EmailStatus.PENDING_APPROVAL, EmailStatus.FAILED},
    EmailStatus.PENDING_APPROVAL: {EmailStatus.APPROVED, EmailStatus.REJECTED, EmailStatus.DRAFT_GENERATED, EmailStatus.FAILED},
    EmailStatus.APPROVED: {EmailStatus.SENDING, EmailStatus.PENDING_APPROVAL, EmailStatus.FAILED},
    EmailStatus.SENDING: {EmailStatus.SENT, EmailStatus.FAILED},
    EmailStatus.SENT: set(),
    EmailStatus.REJECTED: set(),
    EmailStatus.FAILED: {EmailStatus.PROCESSING},
}


class EmailThread(Base):
    __tablename__ = "email_threads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("email_accounts.id"), index=True)
    external_thread_id: Mapped[str] = mapped_column(String(255), index=True)
    subject: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    __table_args__ = (UniqueConstraint("account_id", "external_thread_id", name="uq_thread_account_ext"),)


class Email(Base):
    __tablename__ = "emails"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    account_id: Mapped[int] = mapped_column(ForeignKey("email_accounts.id"), index=True)
    thread_id: Mapped[int | None] = mapped_column(ForeignKey("email_threads.id"), nullable=True, index=True)
    external_message_id: Mapped[str] = mapped_column(String(255), index=True)
    external_thread_id: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)

    sender: Mapped[str] = mapped_column(String(320), index=True)
    sender_name: Mapped[str | None] = mapped_column(String(200), nullable=True)
    recipient: Mapped[str] = mapped_column(String(320))
    subject: Mapped[str] = mapped_column(String(500))
    body_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    body_html: Mapped[str | None] = mapped_column(Text, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    has_attachments: Mapped[bool] = mapped_column(Boolean, default=False)
    in_reply_to: Mapped[str | None] = mapped_column(String(255), nullable=True)
    labels: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON array

    status: Mapped[EmailStatus] = mapped_column(Enum(EmailStatus), default=EmailStatus.RECEIVED, index=True)
    requires_reply: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    thread: Mapped[EmailThread | None] = relationship()
    classification: Mapped["EmailClassification | None"] = relationship(back_populates="email", uselist=False)
    draft: Mapped["Draft | None"] = relationship(back_populates="email", uselist=False)

    __table_args__ = (UniqueConstraint("account_id", "external_message_id", name="uq_email_account_ext_msg"),)


class EmailClassification(Base):
    __tablename__ = "email_classifications"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email_id: Mapped[int] = mapped_column(ForeignKey("emails.id"), unique=True, index=True)
    category: Mapped[str] = mapped_column(String(50))
    intent: Mapped[str] = mapped_column(String(80))
    priority: Mapped[str] = mapped_column(String(20))
    urgency: Mapped[str] = mapped_column(String(50))
    sentiment: Mapped[str] = mapped_column(String(30))
    requires_reply: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_action: Mapped[bool] = mapped_column(Boolean, default=False)
    contains_deadline: Mapped[bool] = mapped_column(Boolean, default=False)
    contains_meeting_request: Mapped[bool] = mapped_column(Boolean, default=False)
    contains_sensitive_info: Mapped[bool] = mapped_column(Boolean, default=False)
    requires_human_review: Mapped[bool] = mapped_column(Boolean, default=False)
    confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    model: Mapped[str | None] = mapped_column(String(100), nullable=True)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    email: Mapped[Email] = relationship(back_populates="classification")
