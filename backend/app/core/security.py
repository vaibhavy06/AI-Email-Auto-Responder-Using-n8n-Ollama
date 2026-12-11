import base64
import hashlib
import hmac
import os
import secrets

from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, Request, status

from app.config import get_settings

settings = get_settings()


def _fernet() -> Fernet:
    """Derive a stable Fernet key from API_SECRET_KEY."""
    digest = hashlib.sha256((settings.api_secret_key + "::token-enc").encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    return _fernet().decrypt(value.encode()).decode()


def new_send_token() -> str:
    return secrets.token_urlsafe(32)


def constant_time_equal(a: str, b: str) -> bool:
    return hmac.compare_digest(a, b)


def require_internal_key(request: Request) -> None:
    """Dependency for machine-to-machine endpoints (n8n -> backend)."""
    key = request.headers.get("X-API-Key", "")
    if not key or not constant_time_equal(key, settings.internal_api_key):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Invalid internal API key")


def generate_state() -> str:
    return secrets.token_urlsafe(24)
