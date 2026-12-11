from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Draft, DraftStatus, Email
from app.schemas import DraftGenerateRequest, DraftUpdate
from app.services.approval_service import ApprovalService
from app.services.email_processor import EmailProcessor
from app.services.ollama_service import OllamaService
from app.services.response_generator import ResponseGenerator
from app.services.validation_service import ValidationService

router = APIRouter(prefix="/api/drafts", tags=["drafts"])


def _serialize(d: Draft) -> dict:
    return {
        "id": d.id,
        "email_id": d.email_id,
        "subject": d.subject,
        "body": d.body,
        "tone": d.tone,
        "status": d.status.value if hasattr(d.status, "value") else d.status,
        "model": d.model,
        "validation_result": d.validation_result,
        "created_at": d.created_at.isoformat() if d.created_at else None,
        "updated_at": d.updated_at.isoformat() if d.updated_at else None,
        "email": {
            "id": d.email.id, "sender": d.email.sender, "sender_name": d.email.sender_name,
            "subject": d.email.subject,
            "preview": (d.email.body_text or "")[:300],
            "received_at": d.email.received_at.isoformat() if d.email.received_at else None,
        } if d.email else None,
        "classification": {
            "category": d.email.classification.category,
            "intent": d.email.classification.intent,
            "priority": d.email.classification.priority,
            "confidence": d.email.classification.confidence,
        } if d.email and d.email.classification else None,
        "approval": {
            "action": d.approval.action,
            "send_token": d.approval.send_token if d.approval and d.approval.action == "approved" else None,
        } if d.approval else None,
    }


@router.get("")
def list_drafts(
    db: Session = Depends(get_db),
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    q = db.query(Draft)
    if status:
        q = q.filter(Draft.status == status.upper())
    total = q.count()
    items = q.order_by(Draft.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size,
            "items": [_serialize(d) for d in items]}


@router.get("/{draft_id}")
def get_draft(draft_id: int, db: Session = Depends(get_db)):
    d = db.query(Draft).filter(Draft.id == draft_id).first()
    if not d:
        raise HTTPException(404, "Draft not found")
    return _serialize(d)


@router.post("/generate")
async def generate(req: DraftGenerateRequest, db: Session = Depends(get_db)):
    """Generate (or regenerate) a draft for an email."""
    if req.email_id:
        email = db.query(Email).filter(Email.id == req.email_id).first()
    elif req.draft_id:
        d = db.query(Draft).filter(Draft.id == req.draft_id).first()
        email = d.email if d else None
    else:
        raise HTTPException(400, "Provide email_id or draft_id")
    if not email:
        raise HTTPException(404, "Email not found")

    processor = EmailProcessor(db)
    # Ensure classification exists
    if not email.classification:
        await processor.reclassify(email)
        db.refresh(email)
    draft = await processor._generate_draft(email)
    return _serialize(draft)


@router.put("/{draft_id}")
def update_draft(draft_id: int, payload: DraftUpdate, db: Session = Depends(get_db)):
    d = db.query(Draft).filter(Draft.id == draft_id).first()
    if not d:
        raise HTTPException(404, "Draft not found")
    if d.status in (DraftStatus.SENT, DraftStatus.REJECTED):
        raise HTTPException(409, f"Cannot edit draft in status {d.status}")
    if payload.subject is not None:
        d.subject = payload.subject
    if payload.body is not None:
        d.body = payload.body
    if payload.tone is not None:
        d.tone = payload.tone
    db.commit()
    db.refresh(d)
    return _serialize(d)


@router.post("/{draft_id}/regenerate")
async def regenerate(draft_id: int, db: Session = Depends(get_db)):
    d = db.query(Draft).filter(Draft.id == draft_id).first()
    if not d:
        raise HTTPException(404, "Draft not found")
    if d.status in (DraftStatus.SENT, DraftStatus.REJECTED):
        raise HTTPException(409, f"Cannot regenerate draft in status {d.status}")
    draft = await EmailProcessor(db)._generate_draft(d.email)
    return _serialize(draft)
