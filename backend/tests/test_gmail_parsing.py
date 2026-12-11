import base64

from app.services.gmail_service import GmailService


def _b64(data: str) -> str:
    return base64.urlsafe_b64encode(data.encode()).decode().rstrip("=")


def _message(payload: dict, msg_id="m1", thread="t1") -> dict:
    return {
        "id": msg_id,
        "threadId": thread,
        "internalDate": "1733000000000",
        "labelIds": ["INBOX", "UNREAD"],
        "payload": payload,
    }


def test_parse_simple_text_email():
    payload = {
        "mimeType": "text/plain",
        "headers": [
            {"name": "From", "value": "Alice <alice@example.com>"},
            {"name": "To", "value": "me@example.com"},
            {"name": "Subject", "value": "Hello"},
        ],
        "body": {"data": _b64("Hi there, can we meet?")},
    }
    parsed = GmailService().parse_message(_message(payload))
    assert parsed["external_message_id"] == "m1"
    assert parsed["thread_id"] == "t1"
    assert parsed["sender"] == "alice@example.com"
    assert parsed["sender_name"] == "Alice"
    assert parsed["subject"] == "Hello"
    assert "meet" in parsed["body"]
    assert parsed["has_attachments"] is False


def test_parse_multipart_with_attachment():
    payload = {
        "mimeType": "multipart/mixed",
        "headers": [
            {"name": "From", "value": "bob@example.com"},
            {"name": "Subject", "value": "Report"},
        ],
        "parts": [
            {"mimeType": "text/plain", "body": {"data": _b64("See attached.")}},
            {"mimeType": "application/pdf", "filename": "report.pdf",
             "body": {"attachmentId": "x", "size": 1234}},
        ],
    }
    parsed = GmailService().parse_message(_message(payload))
    assert parsed["body"] == "See attached."
    assert parsed["has_attachments"] is True


def test_build_mime_threads_reply():
    gmail = GmailService()
    mime = gmail._build_mime("a@b.com", "Hello", "Reply body", in_reply_to="<orig@x>")
    assert "Re: Hello" in mime
    assert "In-Reply-To: <orig@x>" in mime
