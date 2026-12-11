import pytest

from app.models import EmailAccount, EmailStatus, User
from app.schemas import EmailIn
from app.services.email_processor import EmailProcessor


def _account(db):
    user = User(email="me@example.com")
    db.add(user)
    db.flush()
    acc = EmailAccount(user_id=user.id, provider="gmail", email_address="me@example.com",
                       is_connected=True)
    db.add(acc)
    db.commit()
    return acc


@pytest.mark.asyncio
async def test_ingest_is_idempotent(db_session, sample_email_payload):
    acc = _account(db_session)
    p = EmailIn(**sample_email_payload)
    e1 = await EmailProcessor(db_session).ingest(p, acc, run_ai=False)
    e2 = await EmailProcessor(db_session).ingest(p, acc, run_ai=False)
    assert e1.id == e2.id
    assert db_session.query(type(e1)).count() == 1


@pytest.mark.asyncio
async def test_ingest_creates_thread(db_session, sample_email_payload):
    acc = _account(db_session)
    e = await EmailProcessor(db_session).ingest(EmailIn(**sample_email_payload), acc, run_ai=False)
    assert e.external_thread_id == "thread-001"
    assert e.thread is not None
    assert e.status == EmailStatus.RECEIVED


@pytest.mark.asyncio
async def test_ingest_different_messages_same_thread(db_session, sample_email_payload):
    acc = _account(db_session)
    proc = EmailProcessor(db_session)
    e1 = await proc.ingest(EmailIn(**sample_email_payload), acc, run_ai=False)
    p2 = dict(sample_email_payload, external_message_id="msg-002")
    e2 = await proc.ingest(EmailIn(**p2), acc, run_ai=False)
    assert e1.thread_id == e2.thread_id
    assert e1.id != e2.id
