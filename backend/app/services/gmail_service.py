import base64
import logging
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode

import httpx

from app.config import get_settings
from app.core.exceptions import GmailAuthError
from app.core.security import decrypt_secret, encrypt_secret

logger = logging.getLogger(__name__)
settings = get_settings()

GOOGLE_AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_URL = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO_URL = "https://www.googleapis.com/oauth2/v2/userinfo"
GMAIL_API = "https://gmail.googleapis.com/gmail/v1/users/me"


def _b64url_decode(data: str) -> str:
    pad = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + pad).decode("utf-8", errors="replace")


class GmailService:
    """Gmail API client: OAuth2 flow, message/thread retrieval, sending."""

    # ── OAuth ──────────────────────────────────────────────────────────
    def auth_url(self, state: str, redirect_uri: str | None = None) -> str:
        params = {
            "client_id": settings.google_client_id,
            "redirect_uri": redirect_uri or settings.google_redirect_uri,
            "response_type": "code",
            "scope": " ".join(settings.scopes_list),
            "access_type": "offline",
            "prompt": "consent",
            "state": state,
        }
        return f"{GOOGLE_AUTH_URL}?{urlencode(params)}"

    async def exchange_code(self, code: str, redirect_uri: str | None = None) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(GOOGLE_TOKEN_URL, data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": redirect_uri or settings.google_redirect_uri,
            })
            if r.status_code != 200:
                raise GmailAuthError(f"Token exchange failed: {r.text[:300]}")
            return r.json()

    async def refresh_access_token(self, refresh_token: str) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.post(GOOGLE_TOKEN_URL, data={
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
                "refresh_token": refresh_token,
                "grant_type": "refresh_token",
            })
            if r.status_code != 200:
                raise GmailAuthError(f"Token refresh failed: {r.text[:300]}")
            return r.json()

    async def get_user_email(self, access_token: str) -> str:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.get(GOOGLE_USERINFO_URL, headers={"Authorization": f"Bearer {access_token}"})
            r.raise_for_status()
            return r.json()["email"]

    # ── Authenticated requests ─────────────────────────────────────────
    async def _request(self, method: str, path: str, access_token: str,
                       params: dict | None = None, json: dict | None = None,
                       _retry: bool = True) -> dict:
        async with httpx.AsyncClient(timeout=30) as client:
            r = await client.request(
                method, f"{GMAIL_API}{path}",
                headers={"Authorization": f"Bearer {access_token}"},
                params=params, json=json,
            )
            if r.status_code == 401 and _retry:
                return await self._request(method, path, access_token, params, json, _retry=False)
            if r.status_code == 429:
                raise GmailAuthError("Gmail API rate limit hit; retry later")
            if r.status_code >= 400:
                raise GmailAuthError(f"Gmail API error {r.status_code}: {r.text[:300]}")
            return r.json() if r.content else {}

    # ── Message parsing ────────────────────────────────────────────────
    def _headers(self, payload: dict) -> dict:
        return {h["name"].lower(): h["value"] for h in payload.get("headers", [])}

    def _extract_body(self, payload: dict) -> tuple[str | None, str | None]:
        """Return (text/plain, text/html) decoded bodies."""
        text_body = html_body = None

        def walk(part: dict):
            nonlocal text_body, html_body
            mime = part.get("mimeType", "")
            data = part.get("body", {}).get("data")
            if data:
                decoded = _b64url_decode(data)
                if mime == "text/plain" and text_body is None:
                    text_body = decoded
                elif mime == "text/html" and html_body is None:
                    html_body = decoded
            for sub in part.get("parts", []) or []:
                walk(sub)

        walk(payload)
        # Fallback: single-part message
        if text_body is None and payload.get("mimeType") == "text/plain":
            data = payload.get("body", {}).get("data")
            if data:
                text_body = _b64url_decode(data)
        return text_body, html_body

    async def get_message(self, message_id: str, access_token: str) -> dict:
        return await self._request("GET", f"/messages/{message_id}", access_token,
                                   params={"format": "full"})

    async def list_new_messages(self, access_token: str, query: str = "is:unread",
                                max_results: int = 25) -> list[dict]:
        data = await self._request("GET", "/messages", access_token,
                                   params={"q": query, "maxResults": max_results})
        return data.get("messages", [])

    def parse_message(self, raw: dict) -> dict:
        """Normalize a Gmail API message into our EmailIn schema."""
        payload = raw.get("payload", {})
        headers = self._headers(payload)
        text, html = self._extract_body(payload)
        sender_raw = headers.get("from", "")
        # "Name <email>" -> parts
        sender_name = None
        sender = sender_raw
        if "<" in sender_raw:
            sender_name = sender_raw.split("<")[0].strip().strip('"')
            sender = sender_raw.split("<")[1].split(">")[0].strip()
        return {
            "external_message_id": raw.get("id", ""),
            "thread_id": raw.get("threadId"),
            "sender": sender,
            "sender_name": sender_name,
            "recipient": headers.get("to", ""),
            "subject": headers.get("subject", "(no subject)"),
            "body": text or "",
            "body_html": html,
            "received_at": self._internal_date(raw),
            "in_reply_to": headers.get("in-reply-to"),
            "labels": raw.get("labelIds", []),
            "has_attachments": self._has_attachments(payload),
        }

    def _internal_date(self, raw: dict) -> str:
        try:
            ms = int(raw.get("internalDate", 0))
            return datetime.fromtimestamp(ms / 1000, tz=timezone.utc).isoformat()
        except Exception:
            return datetime.now(timezone.utc).isoformat()

    def _has_attachments(self, payload: dict) -> bool:
        if payload.get("filename"):
            return True
        return any(self._has_attachments(p) for p in payload.get("parts", []) or [])

    async def get_thread(self, thread_id: str, access_token: str) -> list[dict]:
        data = await self._request("GET", f"/threads/{thread_id}", access_token,
                                   params={"format": "full"})
        return [self.parse_message(m) for m in data.get("messages", [])]

    async def send_reply(self, access_token: str, to: str, subject: str,
                         body_text: str, thread_id: str | None = None,
                         in_reply_to: str | None = None) -> dict:
        """Send a reply, threaded when thread_id is provided."""
        message = self._build_mime(to, subject, body_text, in_reply_to)
        payload: dict = {"raw": base64.urlsafe_b64encode(message.encode()).decode().rstrip("=")}
        if thread_id:
            payload["threadId"] = thread_id
        return await self._request("POST", "/messages/send", access_token, json=payload)

    async def create_draft(self, access_token: str, to: str, subject: str,
                           body_text: str, thread_id: str | None = None) -> dict:
        message = self._build_mime(to, subject, body_text)
        payload = {"message": {"raw": base64.urlsafe_b64encode(message.encode()).decode().rstrip("=")}}
        if thread_id:
            payload["message"]["threadId"] = thread_id
        return await self._request("POST", "/drafts", access_token, json=payload)

    def _build_mime(self, to: str, subject: str, body: str,
                    in_reply_to: str | None = None) -> str:
        from email.message import EmailMessage
        from email.utils import formatdate

        msg = EmailMessage()
        msg["To"] = to
        msg["Subject"] = subject if subject.lower().startswith("re:") else f"Re: {subject}"
        msg["Date"] = formatdate(localtime=False)
        msg["MIME-Version"] = "1.0"
        if in_reply_to:
            msg["In-Reply-To"] = in_reply_to
            msg["References"] = in_reply_to
        msg.set_content(body)
        return msg.as_string()

    # ── Token storage helpers ──────────────────────────────────────────
    @staticmethod
    def encrypt_tokens(tokens: dict) -> tuple[str, str | None, datetime | None]:
        access = encrypt_secret(tokens["access_token"])
        refresh = encrypt_secret(tokens["refresh_token"]) if tokens.get("refresh_token") else None
        expiry = None
        if tokens.get("expires_in"):
            expiry = datetime.now(timezone.utc) + timedelta(seconds=int(tokens["expires_in"]))
        return access, refresh, expiry

    @staticmethod
    def decrypt_access_token(account) -> str:
        return decrypt_secret(account.access_token_enc)
