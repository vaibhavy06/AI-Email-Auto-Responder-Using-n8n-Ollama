from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db
from app.models import User, UserSettings
from app.schemas import SettingsUpdate

router = APIRouter(prefix="/api/settings", tags=["settings"])
settings = get_settings()


def _get_or_create(db: Session) -> UserSettings:
    user = db.query(User).first()
    if not user:
        from app.api.auth import _default_user
        user = _default_user(db)
    s = db.query(UserSettings).filter(UserSettings.user_id == user.id).first()
    if not s:
        s = UserSettings(user_id=user.id)
        db.add(s)
        db.commit()
        db.refresh(s)
    return s


def _serialize(s: UserSettings) -> dict:
    return {
        "name": s.name, "preferred_greeting": s.preferred_greeting,
        "signature": s.signature, "designation": s.designation,
        "organization": s.organization, "language": s.language,
        "default_tone": s.default_tone,
        "default_response_length": s.default_response_length,
        "communication_style": s.communication_style,
        "approval_mode": s.approval_mode,
        "auto_reply_enabled": s.auto_reply_enabled,
        "memory_enabled": s.memory_enabled,
        "notifications_enabled": s.notifications_enabled,
        "ollama_model": settings.ollama_model,
        "kill_switch": settings.kill_switch,
    }


@router.get("")
def get_settings_endpoint(db: Session = Depends(get_db)):
    return _serialize(_get_or_create(db))


@router.put("")
def update_settings(payload: SettingsUpdate, db: Session = Depends(get_db)):
    s = _get_or_create(db)
    data = payload.model_dump(exclude_unset=True)
    for field in ["name", "preferred_greeting", "signature", "designation",
                  "organization", "language", "default_tone",
                  "default_response_length", "communication_style", "approval_mode",
                  "auto_reply_enabled", "memory_enabled", "notifications_enabled"]:
        if field in data and hasattr(s, field):
            setattr(s, field, data[field])
    db.commit()
    db.refresh(s)
    return _serialize(s)
