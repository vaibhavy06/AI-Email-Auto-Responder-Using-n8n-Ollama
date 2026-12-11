import pytest

from app.core.exceptions import DraftStateError
from app.models import (
    Approval, Draft, DraftStatus, Email, EmailAccount, EmailStatus, User, UserSettings,
)
from app.services.approval_service import ApprovalService


def _setup(db):
    user = User(email="me@example.com")
    db.add(user)
    db.flush()
    db.add(UserSettings(user_id=user.id))
    acc = EmailAccount(user_id=user.id, provider="gmail", email_address="me@example.com",
                       is_connected=True)
    db.add(acc)
    db.flush()
    email = Email(account_id=acc.id, external_message_id="m1", external_thread_id="t1",
                  sender="a@b.com", recipient="me@example.com", subject="Hi",
                  body_text="hello", received_at=__import__("datetime").datetime.now(),
                  status=EmailStatus.PENDING_APPROVAL)
    db.add(email)
    db.flush()
    draft = Draft(email_id=email.id, user_id=user.id, subject="Re: Hi", body="Hi there",
                  status=DraftStatus.PENDING)
    db.add(draft)
    db.flush()
    ApprovalService(db).create_pending(draft.id, user.id)
    db.commit()
    return draft, user


def test_approve_issues_single_use_token(db_session):
    draft, user = _setup(db_session)
    approval = ApprovalService(db_session).approve(draft.id, user.id)
    assert approval.action == "approved"
    assert approval.send_token
    assert draft.status == DraftStatus.APPROVED


def test_reject_marks_rejected(db_session):
    draft, user = _setup(db_session)
    ApprovalService(db_session).reject(draft.id, user.id)
    db_session.refresh(draft)
    assert draft.status == DraftStatus.REJECTED
    assert draft.email.status == EmailStatus.REJECTED


def test_cannot_send_unapproved(db_session):
    draft, user = _setup(db_session)
    import asyncio
    acc = db_session.query(EmailAccount).first()
    with pytest.raises(DraftStateError):
        asyncio.run(ApprovalService(db_session).send_approved(draft.id, "bad-token", acc, "tok"))


def test_send_token_single_use(db_session):
    draft, user = _setup(db_session)
    approval = ApprovalService(db_session).approve(draft.id, user.id)
    token = approval.send_token
    # Simulate token already consumed
    approval.send_token_used = True
    db_session.commit()
    acc = db_session.query(EmailAccount).first()
    import asyncio
    with pytest.raises(DraftStateError):
        asyncio.run(ApprovalService(db_session).send_approved(draft.id, token, acc, "tok"))


def test_double_approve_safe(db_session):
    draft, user = _setup(db_session)
    svc = ApprovalService(db_session)
    svc.approve(draft.id, user.id)
    svc.approve(draft.id, user.id)  # should not error or duplicate
    assert db_session.query(Approval).count() == 1
