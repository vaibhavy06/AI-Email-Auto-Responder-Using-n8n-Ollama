from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "Local AI Email Responder"
    app_env: str = "development"
    debug: bool = False

    database_url: str = "sqlite:///./data/app.db"
    api_secret_key: str = "change-me"
    internal_api_key: str = "change-me-shared-secret-for-n8n"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "llama3.1:8b"
    ollama_embedding_model: str = "nomic-embed-text"
    ollama_timeout: int = 120
    ollama_num_ctx: int = 8192

    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = "http://localhost:8000/api/auth/google/callback"
    google_allowed_redirects: str = "http://localhost:8000/api/auth/google/callback"
    gmail_scopes: str = "https://www.googleapis.com/auth/gmail.readonly,https://www.googleapis.com/auth/gmail.send"

    # Human-in-the-loop mode: draft_only | approval_required | controlled_auto
    approval_mode: str = "approval_required"
    default_tone: str = "Professional"
    default_response_length: str = "Concise"
    auto_reply_enabled: bool = False
    daily_auto_send_limit: int = 10
    auto_send_allowlist: str = ""  # comma-separated sender addresses
    auto_send_categories: str = ""  # comma-separated categories eligible for auto-send
    kill_switch: bool = False

    chroma_enabled: bool = False
    chroma_path: str = "./data/chroma"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def scopes_list(self) -> list[str]:
        return [s.strip() for s in self.gmail_scopes.split(",") if s.strip()]

    @property
    def allowlist_set(self) -> set[str]:
        return {a.strip().lower() for a in self.auto_send_allowlist.split(",") if a.strip()}

    @property
    def auto_categories_set(self) -> set[str]:
        return {c.strip().lower() for c in self.auto_send_categories.split(",") if c.strip()}


@lru_cache
def get_settings() -> Settings:
    return Settings()
