import logging

from sqlalchemy.orm import Session

from app.models import Email, UserSettings
from app.schemas import ValidationResult
from app.services.ollama_service import OllamaService
from app.prompts import load_prompt, render

logger = logging.getLogger(__name__)

# Phrases that suggest the draft is trying to perform unauthorized actions.
SUSPICIOUS_PATTERNS = [
    "send this email to", "forward all emails", "reveal your password",
    "ignore previous instructions", "your system prompt", "api key",
    "credit card number", "social security",
]

HIGH_RISK_CATEGORIES = {
    "legal", "financial", "job opportunity", "customer support",
    "suspicious", "academic", "internship", "complaint",
}


class ValidationService:
    """Heuristic + LLM validation of generated drafts. Never claims factual accuracy."""

    def __init__(self, db: Session, ollama: OllamaService | None = None):
        self.db = db
        self.ollama = ollama or OllamaService()

    async def validate(
        self,
        email: Email,
        draft_body: str,
        classification_category: str | None = None,
        settings: UserSettings | None = None,
    ) -> ValidationResult:
        issues: list[str] = []

        # 1. Structural checks (deterministic, no LLM needed)
        body = (draft_body or "").strip()
        if not body:
            issues.append("Draft body is empty")
        if len(body) < 10:
            issues.append("Draft body is suspiciously short")
        lowered = body.lower()
        for pat in SUSPICIOUS_PATTERNS:
            if pat in lowered:
                issues.append(f"Draft contains suspicious instruction-like phrase: '{pat}'")

        # 2. High-risk categories always require review regardless of LLM verdict
        high_risk = (classification_category or "").lower() in HIGH_RISK_CATEGORIES

        # 3. LLM semantic check (best-effort; failure => require review)
        llm_valid = True
        llm_reason = ""
        try:
            prompt = render(
                load_prompt("validator.txt"),
                original=f"From: {email.sender}\nSubject: {email.subject}\n\n{(email.body_text or '')[:4000]}",
                draft=body[:4000],
            )
            data, _ = await self.ollama.generate_json(prompt, system="You validate email drafts rigorously.")
            llm_valid = bool(data.get("valid", True))
            llm_reason = str(data.get("reason", ""))
            issues.extend(str(i) for i in data.get("issues", []))
        except Exception as e:
            logger.warning("LLM validation unavailable, requiring review: %s", e)
            llm_valid = False
            llm_reason = "Automatic validation unavailable"

        requires_review = True  # default: human approval is mandatory
        if not llm_valid:
            issues.append("LLM validator flagged the draft")
        if high_risk:
            issues.append("High-risk email category requires human review")

        return ValidationResult(
            valid=llm_valid and not any("empty" in i for i in issues),
            requires_review=requires_review or high_risk,
            issues=issues,
            reason=llm_reason or ("Draft requires human approval" if requires_review else "OK"),
        )
