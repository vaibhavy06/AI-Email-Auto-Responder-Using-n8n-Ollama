import logging

from sqlalchemy.orm import Session

from app.models import Email, EmailClassification, EmailStatus
from app.schemas import ClassificationResult
from app.services.ollama_service import OllamaService
from app.prompts import load_prompt, render

logger = logging.getLogger(__name__)

HIGH_RISK_CATEGORIES = {
    "legal", "financial", "job opportunity", "customer support", "suspicious",
    "academic", "internship",
}


class ClassificationService:
    def __init__(self, db: Session, ollama: OllamaService | None = None):
        self.db = db
        self.ollama = ollama or OllamaService()

    async def classify(self, email: Email) -> EmailClassification:
        body = (email.body_text or "")[:8000]
        prompt = render(
            load_prompt("classifier.txt"),
            sender=email.sender,
            sender_name=email.sender_name or email.sender,
            subject=email.subject,
            received_at=email.received_at.isoformat() if email.received_at else "",
            body=body,
        )
        data, latency = await self.ollama.classify_email({"id": email.id}, prompt)
        result = ClassificationResult.model_validate(data)

        # Confidence is NOT a calibrated probability; low confidence or high-risk
        # categories always force human review.
        if result.confidence < 0.6:
            result.requires_human_review = True
        if result.category.lower() in HIGH_RISK_CATEGORIES:
            result.requires_human_review = True

        classification = EmailClassification(
            email_id=email.id,
            category=result.category,
            intent=result.intent,
            priority=result.priority,
            urgency=result.urgency,
            sentiment=result.sentiment,
            requires_reply=result.requires_reply,
            requires_action=result.requires_action,
            contains_deadline=result.contains_deadline,
            contains_meeting_request=result.contains_meeting_request,
            contains_sensitive_info=result.contains_sensitive_info,
            requires_human_review=result.requires_human_review,
            confidence=result.confidence,
            reason=result.reason,
            model=self.ollama.model,
            latency_ms=latency,
        )
        self.db.add(classification)
        email.status = EmailStatus.CLASSIFIED
        email.requires_reply = result.requires_reply
        self.db.commit()
        return classification
