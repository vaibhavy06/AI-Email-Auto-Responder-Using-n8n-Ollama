from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.security import require_internal_key
from app.database.session import get_db
from app.models import Email, EmailAccount, EmailClassification, EmailStatus, EmailThread, User
from app.schemas import EmailIn
from app.services.email_processor import EmailProcessor

router = APIRouter(prefix="/api/emails", tags=["emails"])


def _account(db: Session) -> EmailAccount:
    user = db.query(User).first()
    account = db.query(EmailAccount).filter(EmailAccount.user_id == user.id).first() if user else None
    if not account or not account.is_connected:
        raise HTTPException(400, "No Gmail account connected")
    return account


def _serialize(e: Email, include_body: bool = False) -> dict:
    cls = e.classification
    d = {
        "id": e.id,
        "external_message_id": e.external_message_id,
        "thread_id": e.external_thread_id,
        "sender": e.sender,
        "sender_name": e.sender_name,
        "recipient": e.recipient,
        "subject": e.subject,
        "received_at": e.received_at.isoformat() if e.received_at else None,
        "has_attachments": e.has_attachments,
        "labels": e.labels,
        "status": e.status.value if hasattr(e.status, "value") else e.status,
        "requires_reply": e.requires_reply,
        "preview": (e.body_text or "")[:200],
        "classification": None,
        "draft_id": e.draft.id if e.draft else None,
    }
    if include_body:
        d["body_text"] = e.body_text
        d["body_html"] = e.body_html
    if cls:
        d["classification"] = {
            "category": cls.category, "intent": cls.intent, "priority": cls.priority,
            "urgency": cls.urgency, "sentiment": cls.sentiment,
            "requires_reply": cls.requires_reply, "requires_action": cls.requires_action,
            "contains_deadline": cls.contains_deadline,
            "contains_meeting_request": cls.contains_meeting_request,
            "contains_sensitive_info": cls.contains_sensitive_info,
            "requires_human_review": cls.requires_human_review,
            "confidence": cls.confidence, "reason": cls.reason,
            "model": cls.model, "latency_ms": cls.latency_ms,
        }
    return d


@router.get("")
def list_emails(
    db: Session = Depends(get_db),
    status: str | None = Query(default=None),
    category: str | None = Query(default=None),
    priority: str | None = Query(default=None),
    search: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    q = db.query(Email)
    if status:
        try:
            q = q.filter(Email.status == EmailStatus(status.upper()))
        except ValueError:
            pass
    if category:
        q = q.join(EmailClassification).filter(EmailClassification.category.ilike(f"%{category}%"))
    if priority:
        q = q.join(EmailClassification).filter(EmailClassification.priority == priority.upper())
    if search:
        like = f"%{search}%"
        q = q.filter((Email.subject.ilike(like)) | (Email.sender.ilike(like)) | (Email.body_text.ilike(like)))
    total = q.count()
    items = (
        q.order_by(Email.received_at.desc())
        .offset((page - 1) * page_size).limit(page_size).all()
    )
    return {"total": total, "page": page, "page_size": page_size,
            "items": [_serialize(e) for e in items]}


@router.get("/{email_id}")
def get_email(email_id: int, db: Session = Depends(get_db)):
    e = db.query(Email).filter(Email.id == email_id).first()
    if not e:
        raise HTTPException(404, "Email not found")
    return _serialize(e, include_body=True)


@router.get("/{email_id}/thread")
def get_thread(email_id: int, db: Session = Depends(get_db)):
    e = db.query(Email).filter(Email.id == email_id).first()
    if not e:
        raise HTTPException(404, "Email not found")
    if not e.external_thread_id:
        return {"thread": [_serialize(e, include_body=True)]}
    msgs = (
        db.query(Email)
        .filter(Email.account_id == e.account_id,
                Email.external_thread_id == e.external_thread_id)
        .order_by(Email.received_at.asc()).all()
    )
    return {"thread": [_serialize(m, include_body=True) for m in msgs]}


@router.post("/ingest", dependencies=[Depends(require_internal_key)])
async def ingest(payload: EmailIn, db: Session = Depends(get_db)):
    """n8n -> backend ingestion endpoint. Idempotent."""
    account = _account(db)
    email = await EmailProcessor(db).ingest(payload, account, run_ai=True)
    return {"id": email.id, "status": email.status.value if hasattr(email.status, "value") else email.status,
            "duplicate": email.external_message_id == payload.external_message_id and email.created_at < datetime.now()}


@router.post("/sync", dependencies=[Depends(require_internal_key)])
async def sync(db: Session = Depends(get_db)):
    """Pull unread Gmail messages and ingest them. Called by n8n monitor workflow."""
    from app.services.gmail_service import GmailService, decrypt_secret
    account = _account(db)
    access_token = await _fresh_token(account, db)
    gmail = GmailService()
    refs = await gmail.list_new_messages(access_token)
    ingested = []
    for ref in refs:
        raw = await gmail.get_message(ref["id"], access_token)
        parsed = gmail.parse_message(raw)
        parsed["account_email"] = account.email_address
        email = await EmailProcessor(db).ingest(EmailIn(**parsed), account, run_ai=True)
        ingested.append(email.id)
    account.last_sync_at = datetime.utcnow()
    db.commit()
    return {"ingested": len(ingested), "email_ids": ingested}


async def _fresh_token(account: EmailAccount, db: Session) -> str:
    from app.services.gmail_service import GmailService
    gmail = GmailService()
    token = decrypt_secret(account.access_token_enc)
    # Refresh if expired or near expiry
    if account.token_expiry and account.token_expiry.replace(tzinfo=None) < datetime.utcnow():
        if not account.refresh_token_enc:
            raise HTTPException(401, "Gmail token expired and no refresh token available")
        tokens = await gmail.refresh_access_token(decrypt_secret(account.refresh_token_enc))
        account.access_token_enc = encrypt_secret_local(tokens["access_token"])
        if tokens.get("refresh_token"):
            account.refresh_token_enc = encrypt_secret_local(tokens["refresh_token"])
        db.commit()
        token = tokens["access_token"]
    return token


def encrypt_secret_local(v: str) -> str:
    from app.core.security import encrypt_secret
    return encrypt_secret(v)


@router.post("/{email_id}/classify", dependencies=[Depends(require_internal_key)])
async def classify(email_id: int, db: Session = Depends(get_db)):
    e = db.query(Email).filter(Email.id == email_id).first()
    if not e:
        raise HTTPException(404, "Email not found")
    cls = await EmailProcessor(db).reclassify(e)
    return {"category": cls.category, "intent": cls.intent, "priority": cls.priority,
            "confidence": cls.confidence}
