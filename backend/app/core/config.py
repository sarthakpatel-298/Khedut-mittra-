from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "KhedutMitra AI"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "dev-only-change-in-production-khedutmitra-2027"
    access_token_expire_minutes: int = 120
    jwt_algorithm: str = "HS256"

    database_url: str = f"sqlite:///{(BASE_DIR / 'khedutmitra.db').as_posix()}"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173"

    data_gov_in_api_key: str = ""
    agmarknet_resource_id: str = "9ef84268-d588-465a-a308-a864a43d0070"
    open_meteo_base_url: str = "https://api.open-meteo.com/v1/forecast"
    # Optional free/low-cost LLM key for phrasing grounded assistant answers
    gemini_api_key: str = ""

    upload_dir: str = str(BASE_DIR / "storage" / "scans")
    max_upload_size_mb: int = 5
    ml_artifacts_dir: str = str(PROJECT_ROOT / "ml" / "artifacts")

    @property
    def effective_database_url(self) -> str:
        url = self.database_url.strip()
        if url.startswith("postgres://"):
            return url.replace("postgres://", "postgresql+psycopg://", 1)
        if url.startswith("postgresql://") and "+psycopg" not in url:
            return url.replace("postgresql://", "postgresql+psycopg://", 1)
        return url

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.effective_database_url.startswith("sqlite")

    def validate_production_secrets(self) -> None:
        if self.app_env.lower() == "production":
            if not self.secret_key or "dev-only" in self.secret_key or len(self.secret_key) < 32:
                raise ValueError(
                    "APP_ENV=production requires a strong SECRET_KEY (>= 32 chars) in environment variables."
                )


@lru_cache
def get_settings() -> Settings:
    return Settings()

