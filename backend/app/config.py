"""Application settings, read from environment variables or backend/.env."""

from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "AI Template Engine"

    # Where uploads, the search index and exports are stored.
    storage_dir: Path = Path("storage")

    # SQLite by default (storage/app.db). Any SQLAlchemy URL works.
    database_url: str = ""

    # Frontend origins allowed to call the API. In .env, give a JSON list:
    # CORS_ORIGINS=["http://localhost:3000"]
    cors_origins: list[str] = ["http://localhost:3000", "http://127.0.0.1:3000"]

    # Ollama (local LLM)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "gemma3"
    llm_timeout_seconds: float = 120.0

    # Largest accepted upload, per file.
    max_upload_mb: int = 50

    # Sentence-transformers model used to embed document chunks.
    embedding_model: str = "all-MiniLM-L6-v2"

    @model_validator(mode="after")
    def _defaults(self) -> "Settings":
        if not self.database_url:
            self.database_url = f"sqlite:///{(self.storage_dir / 'app.db').as_posix()}"
        return self

    def project_dir(self, project_id: str) -> Path:
        """Folder holding one project's uploads, search index and exports."""
        return self.storage_dir / "projects" / project_id

    @property
    def uploads_dir(self) -> Path:
        return self.storage_dir / "uploads"

    @property
    def exports_dir(self) -> Path:
        return self.storage_dir / "exports"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
