import time

from fastapi import APIRouter, Depends
from app.core.security import require_internal_key
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database.session import get_db, engine
from app.models import Email, WorkflowExecution
from app.services.ollama_service import OllamaService

router = APIRouter(tags=["system"])
settings = get_settings()
_started = time.time()


@router.get("/api/health")
def health():
    return {"status": "ok", "app": settings.app_name, "uptime_s": int(time.time() - _started)}


@router.get("/api/system/status")
def system_status(db: Session = Depends(get_db)):
    ollama = OllamaService()
    import asyncio
    ollama_health = asyncio.run(ollama.health())
    wf_failures = db.query(func.count(WorkflowExecution.id)).filter(
        WorkflowExecution.status == "failed").scalar() or 0
    return {
        "backend": "ok",
        "database": "ok",
        "ollama": {
            "available": ollama_health.get("available", False),
            "base_url": settings.ollama_base_url,
            "model": settings.ollama_model,
            "models_installed": ollama_health.get("models", []),
            "error": ollama_health.get("error"),
        },
        "approval_mode": settings.approval_mode,
        "kill_switch": settings.kill_switch,
        "failed_workflows": wf_failures,
        "version": "0.1.0",
    }


@router.get("/api/ai/health")
async def ai_health():
    ollama = OllamaService()
    return await ollama.health()


@router.get("/api/ai/models")
async def ai_models():
    h = await OllamaService().health()
    return {"current": settings.ollama_model, "available": h.get("models", []),
            "healthy": h.get("available", False)}


@router.post("/api/system/workflow-failure")
def workflow_failure(payload: dict, db: Session = Depends(get_db),
                      _key=Depends(require_internal_key)):
    from app.models import AuditLog
    db.add(AuditLog(actor="n8n", action="workflow.failed",
                    entity_type="workflow",
                    detail=str(payload)[:1000]))
    db.commit()
    return {"logged": True}


@router.post("/api/system/daily-summary")
def daily_summary(payload: dict, db: Session = Depends(get_db),
                  _key=Depends(require_internal_key)):
    from app.models import AuditLog
    db.add(AuditLog(actor="n8n", action="daily.summary",
                    entity_type="summary", detail=str(payload.get("summary", ""))[:2000]))
    db.commit()
    return {"stored": True}
