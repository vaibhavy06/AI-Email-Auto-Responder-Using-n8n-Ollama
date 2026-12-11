import secrets
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import decrypt_secret, encrypt_secret, require_internal_key
from app.database.session import get_db
from app.models import AuditLog, EmailAccount, User, UserSettings
from app.services.gmail_service import GmailService

router = APIRouter(prefix="/api/auth", tags=["auth"])
settings = get_settings()
gmail = GmailService()

# Simple in-memory OAuth state store (single-user local app)
_oauth_states: dict[str, datetime] = {}


def _prune_states() -> None:
    now = datetime.now(timezone.utc)
    for k in [k for k, v in _oauth_states.items() if now - v > timedelta(minutes=10)]:
        _oauth_states.pop(k, None)


def _default_user(db: Session) -> User:
    user = db.query(User).first()
    if not user:
        user = User(email="local@user", name="Me")
        db.add(user)
        db.flush()
        db.add(UserSettings(user_id=user.id))
        db.commit()
        db.refresh(user)
    return user


@router.get("/google/connect")
def connect(redirect_uri: str | None = Query(default=None)):
    if not settings.google_client_id:
        raise HTTPException(400, "Google OAuth not configured. Set GOOGLE_CLIENT_ID/SECRET in .env")
    allowed = {settings.google_redirect_uri} | {
        u.strip() for u in settings.google_allowed_redirects.split(",") if u.strip()
    }
    target = redirect_uri or settings.google_redirect_uri
    if target not in allowed:
        raise HTTPException(400, "redirect_uri not in allowed list")
    state = secrets.token_urlsafe(24)
    _prune_states()
    _oauth_states[state] = datetime.now(timezone.utc)
    return {"auth_url": gmail.auth_url(state, target), "state": state}


@router.get("/google/callback")
async def callback(code: str, state: str, db: Session = Depends(get_db)):
    _prune_states()
    if state not in _oauth_states:
        raise HTTPException(400, "Invalid or expired OAuth state")
    _oauth_states.pop(state, None)

    try:
        tokens = await gmail.exchange_code(code)
        access_token = tokens["access_token"]
        user_email = await gmail.get_user_email(access_token)
    except Exception as e:
        raise HTTPException(502, f"Gmail OAuth failed: {e}")

    user = _default_user(db)
    account = db.query(EmailAccount).filter(EmailAccount.user_id == user.id).first()
    access_enc, refresh_enc, expiry = GmailService.encrypt_tokens(tokens)
    if account is None:
        account = EmailAccount(user_id=user.id, provider="gmail", email_address=user_email)
        db.add(account)
    account.email_address = user_email
    account.access_token_enc = access_enc
    account.refresh_token_enc = refresh_enc or account.refresh_token_enc
    account.token_expiry = expiry
    account.scopes = " ".join(settings.scopes_list)
    account.is_connected = True
    db.add(AuditLog(user_id=user.id, actor="user", action="gmail.connected",
                    entity_type="email_account", entity_id=account.id))
    db.commit()
    return RedirectResponse("/settings?gmail=connected", status_code=302)


@router.get("/status")
def status(db: Session = Depends(get_db)):
    user = _default_user(db)
    account = db.query(EmailAccount).filter(EmailAccount.user_id == user.id).first()
    return {
        "connected": bool(account and account.is_connected),
        "email": account.email_address if account else None,
        "provider": "gmail" if account else None,
        "last_sync_at": account.last_sync_at.isoformat() if account and account.last_sync_at else None,
    }


@router.post("/disconnect")
def disconnect(db: Session = Depends(get_db)):
    user = _default_user(db)
    account = db.query(EmailAccount).filter(EmailAccount.user_id == user.id).first()
    if account:
        account.is_connected = False
        account.access_token_enc = None
        account.refresh_token_enc = None
        db.add(AuditLog(user_id=user.id, actor="user", action="gmail.disconnected",
                        entity_type="email_account", entity_id=account.id))
        db.commit()
    return {"disconnected": True}
