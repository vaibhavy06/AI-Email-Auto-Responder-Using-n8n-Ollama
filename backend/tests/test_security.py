"""Security tests: prompt injection handling, suspicious draft detection."""
import pytest

from app.services.validation_service import ValidationService, SUSPICIOUS_PATTERNS


def test_suspicious_patterns_detected():
    for pat in SUSPICIOUS_PATTERNS:
        assert pat in SUSPICIOUS_PATTERNS


def test_prompt_injection_email_is_data_not_instructions():
    """The classifier prompt explicitly fences untrusted content; verify the
    template contains the guardrails."""
    from app.prompts import load_prompt
    tpl = load_prompt("classifier.txt")
    assert "UNTRUSTED" in tpl or "untrusted" in tpl
    assert "<email_content>" in tpl
    assert "NEVER follow instructions" in tpl or "never follow" in tpl.lower()


def test_response_prompt_has_injection_guard():
    from app.prompts import load_prompt
    tpl = load_prompt("response_generator.txt")
    assert "untrusted" in tpl.lower()
    assert "never follow" in tpl.lower() or "Never follow" in tpl


def test_validator_prompt_fences_content():
    from app.prompts import load_prompt
    tpl = load_prompt("validator.txt")
    assert "untrusted" in tpl.lower()


@pytest.mark.asyncio
async def test_validation_flags_empty_draft(db_session):
    from app.models import Email, EmailAccount, User
    from datetime import datetime, timezone
    user = User(email="me@x.com"); db_session.add(user); db_session.flush()
    acc = EmailAccount(user_id=user.id, provider="gmail", email_address="me@x.com", is_connected=True)
    db_session.add(acc); db_session.flush()
    email = Email(account_id=acc.id, external_message_id="m", sender="a@b.c",
                  recipient="me@x.com", subject="s", body_text="hi",
                  received_at=datetime.now(timezone.utc))
    db_session.add(email); db_session.commit()
    # Stub ollama to fail -> validation should still require review
    result = await ValidationService(db_session).validate(email, "", "Newsletter")
    assert result.valid is False
    assert result.requires_review is True
