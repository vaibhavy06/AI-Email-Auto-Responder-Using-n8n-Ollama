from sqlalchemy.orm import Session

from app.models import Email

MAX_MESSAGES = 10
MAX_CHARS_PER_MESSAGE = 1500


class ContextService:
    """Level-1 thread memory: retrieve prior messages in the same Gmail thread."""

    def __init__(self, db: Session):
        self.db = db

    def thread_history(self, email: Email) -> list[dict]:
        if not email.external_thread_id:
            return []
        msgs = (
            self.db.query(Email)
            .filter(
                Email.account_id == email.account_id,
                Email.external_thread_id == email.external_thread_id,
                Email.id != email.id,
            )
            .order_by(Email.received_at.asc())
            .limit(MAX_MESSAGES)
            .all()
        )
        return [
            {
                "from": m.sender,
                "to": m.recipient,
                "subject": m.subject,
                "date": m.received_at.isoformat() if m.received_at else "",
                "body": (m.body_text or "")[:MAX_CHARS_PER_MESSAGE],
            }
            for m in msgs
        ]

    def format_thread_history(self, history: list[dict]) -> str:
        if not history:
            return "(no prior messages in this thread)"
        parts = []
        for i, m in enumerate(history, 1):
            parts.append(
                f"--- Message {i} ---\nFrom: {m['from']}\nDate: {m['date']}\n"
                f"Subject: {m['subject']}\n{m['body']}"
            )
        return "\n\n".join(parts)
