class AppError(Exception):
    """Base application error with a safe, user-facing message."""

    def __init__(self, message: str, status_code: int = 500, detail: str | None = None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.detail = detail


class OllamaUnavailableError(AppError):
    def __init__(self, detail: str | None = None):
        super().__init__(
            "Local AI service (Ollama) is unavailable. Start Ollama and pull the configured model.",
            status_code=503,
            detail=detail,
        )


class GmailAuthError(AppError):
    def __init__(self, detail: str | None = None):
        super().__init__("Gmail authentication failed or token expired.", status_code=401, detail=detail)


class DraftStateError(AppError):
    def __init__(self, message: str):
        super().__init__(message, status_code=409)
