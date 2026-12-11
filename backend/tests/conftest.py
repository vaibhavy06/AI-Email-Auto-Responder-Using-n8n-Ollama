import os
import sys
from pathlib import Path

import pytest

# Point the app at a dedicated test DB BEFORE any app module is imported.
_TEST_DB = Path(__file__).resolve().parent.parent / "data" / "test.db"
_TEST_DB.parent.mkdir(parents=True, exist_ok=True)
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DB}"
os.environ.setdefault("API_SECRET_KEY", "test-secret")
os.environ.setdefault("INTERNAL_API_KEY", "test-internal")

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.database.session import Base, SessionLocal, engine  # noqa: E402
from app import models  # noqa: E402,F401


@pytest.fixture(autouse=True)
def clean_db():
    Base.metadata.create_all(bind=engine)
    session = SessionLocal()
    for table in reversed(Base.metadata.sorted_tables):
        session.execute(table.delete())
    session.commit()
    yield session
    session.close()


@pytest.fixture()
def db_session(clean_db):
    return clean_db


@pytest.fixture()
def sample_email_payload():
    return {
        "external_message_id": "msg-001",
        "thread_id": "thread-001",
        "sender": "boss@example.com",
        "sender_name": "Boss",
        "recipient": "me@example.com",
        "subject": "Q4 Report",
        "body": "Please send the Q4 report by Friday.",
        "received_at": "2026-12-01T10:00:00+00:00",
        "labels": ["INBOX"],
        "has_attachments": False,
    }
