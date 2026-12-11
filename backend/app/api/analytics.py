from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.models import (
    AuditLog, Draft, DraftStatus, Email, EmailClassification, EmailStatus,
    SentEmail, WorkflowExecution,
)

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


def _day_ago(n: int) -> datetime:
    return datetime.now(timezone.utc) - timedelta(days=n)


@router.get("/overview")
def overview(db: Session = Depends(get_db)):
    total = db.query(Email).count()
    unread = db.query(Email).filter(Email.status == EmailStatus.RECEIVED).count()
    requires_reply = db.query(Email).filter(Email.requires_reply.is_(True)).count()
    drafts = db.query(Draft).count()
    pending = db.query(Draft).filter(Draft.status == DraftStatus.PENDING).count()
    sent = db.query(SentEmail).count()
    failed = db.query(Email).filter(Email.status == EmailStatus.FAILED).count()
    approved = db.query(Draft).filter(Draft.status == DraftStatus.APPROVED).count()
    rejected = db.query(Draft).filter(Draft.status == DraftStatus.REJECTED).count()
    return {
        "total_emails": total, "unprocessed": unread, "requires_reply": requires_reply,
        "drafts": drafts, "pending_approvals": pending, "approved": approved,
        "rejected": rejected, "sent": sent, "failed": failed,
    }


@router.get("/categories")
def categories(db: Session = Depends(get_db)):
    rows = (
        db.query(EmailClassification.category, func.count())
        .group_by(EmailClassification.category).all()
    )
    return {"categories": [{"name": c or "Unclassified", "count": n} for c, n in rows]}


@router.get("/priority")
def priority(db: Session = Depends(get_db)):
    rows = (
        db.query(EmailClassification.priority, func.count())
        .group_by(EmailClassification.priority).all()
    )
    return {"priorities": [{"name": p or "Unknown", "count": n} for p, n in rows]}


@router.get("/activity")
def activity(db: Session = Depends(get_db), days: int = Query(default=14, ge=1, le=90)):
    since = _day_ago(days)
    rows = (
        db.query(func.date(Email.received_at), func.count())
        .filter(Email.received_at >= since)
        .group_by(func.date(Email.received_at))
        .order_by(func.date(Email.received_at))
        .all()
    )
    return {"activity": [{"date": str(d), "count": n} for d, n in rows]}


@router.get("/latency")
def latency(db: Session = Depends(get_db), days: int = Query(default=7, ge=1, le=90)):
    since = _day_ago(days)
    cls = (
        db.query(func.avg(EmailClassification.latency_ms), func.count())
        .filter(EmailClassification.created_at >= since)
        .first()
    )
    wf = (
        db.query(func.avg(WorkflowExecution.latency_ms), func.count())
        .filter(WorkflowExecution.created_at >= since, WorkflowExecution.status == "success")
        .first()
    )
    return {
        "avg_classification_ms": int(cls[0]) if cls and cls[0] else None,
        "classification_count": cls[1] if cls else 0,
        "avg_workflow_ms": int(wf[0]) if wf and wf[0] else None,
        "workflow_count": wf[1] if wf else 0,
    }
