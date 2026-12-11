from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import Approval, Draft, DraftStatus
from app.schemas import ApprovalAction, SendRequest
from app.services.approval_service import ApprovalService

router = APIRouter(prefix="/api/approvals", tags=["approvals"])


def _serialize(a: Approval) -> dict:
    d = a.draft
    return {
        "id": a.id,
        "draft_id": a.draft_id,
        "action": a.action,
        "decided_at": a.decided_at.isoformat() if a.decided_at else None,
        "draft": {
            "id": d.id, "subject": d.subject, "body": d.body, "tone": d.tone,
            "status": d.status.value if hasattr(d.status, "value") else d.status,
            "model": d.model, "validation_result": d.validation_result,
            "email": {
                "id": d.email.id, "sender": d.email.sender, "sender_name": d.email.sender_name,
                "subject": d.email.subject,
                "body": (d.email.body_text or "")[:4000],
                "received_at": d.email.received_at.isoformat() if d.email.received_at else None,
            } if d.email else None,
            "classification": {
                "category": d.email.classification.category if d.email and d.email.classification else None,
                "intent": d.email.classification.intent if d.email and d.email.classification else None,
                "priority": d.email.classification.priority if d.email and d.email.classification else None,
                "confidence": d.email.classification.confidence if d.email and d.email.classification else None,
            },
            "approval": {
                "action": d.approval.action if d.approval else None,
                "send_token": d.approval.send_token if d.approval and d.approval.action == "approved" and not d.approval.send_token_used else None,
            },
        },
    }


@router.get("")
def list_approvals(
    db: Session = Depends(get_db),
    action: str | None = Query(default="pending"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    q = db.query(Approval)
    if action and action != "all":
        q = q.filter(Approval.action == action)
    total = q.count()
    items = q.order_by(Approval.created_at.desc()).offset((page - 1) * page_size).limit(page_size).all()
    return {"total": total, "page": page, "page_size": page_size,
            "items": [_serialize(a) for a in items]}


@router.post("/{draft_id}/approve")
def approve(draft_id: int, payload: ApprovalAction, db: Session = Depends(get_db)):
    try:
        a = ApprovalService(db).approve(
            draft_id, user_id=1,
            edited_body=payload.edited_body, edited_subject=payload.edited_subject)
    except Exception as e:
        raise HTTPException(409, str(e))
    return _serialize(a)


@router.post("/{draft_id}/reject")
def reject(draft_id: int, db: Session = Depends(get_db)):
    try:
        a = ApprovalService(db).reject(draft_id, user_id=1)
    except Exception as e:
        raise HTTPException(409, str(e))
    return _serialize(a)


@router.post("/{draft_id}/send")
async def send(draft_id: int, payload: SendRequest, db: Session = Depends(get_db)):
    """n8n send workflow endpoint. Requires the single-use send_token issued at approval."""
    from app.api.emails import _account, _fresh_token
    from app.models import EmailAccount
    draft = db.query(Draft).filter(Draft.id == draft_id).first()
    if not draft:
        raise HTTPException(404, "Draft not found")
    account = _account(db)
    access_token = await _fresh_token(account, db)
    try:
        sent = await ApprovalService(db).send_approved(
            draft_id, payload.send_token, account, access_token)
    except Exception as e:
        raise HTTPException(409, str(e))
    return {"sent": True, "external_message_id": sent.external_message_id}
