"""Application settings, read from environment variables / `.env` with safe defaults.

Field names follow `.env.example` (`MERIDIAN_*` prefix). Every field has a default so the
app runs with no `.env` file at all, per CLAUDE.md's "honest degradation" principle.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[4]
DATA_LOCAL_DIR = ROOT_DIR / "data" / "local"
DEFAULT_DATABASE_URL = f"sqlite:///{(DATA_LOCAL_DIR / 'meridian.db').as_posix()}"
DEFAULT_ALLOWED_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="MERIDIAN_",
        env_file=str(ROOT_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = Field(default="development", validation_alias="MERIDIAN_ENV")
    low_resource_mode: bool = True
    database_url: str = DEFAULT_DATABASE_URL
    allowed_origins_csv: str = Field(
        default=DEFAULT_ALLOWED_ORIGINS, validation_alias="MERIDIAN_ALLOWED_ORIGINS"
    )
    alpha_vantage_api_key: str | None = Field(
        default=None, validation_alias="MERIDIAN_ALPHA_VANTAGE_API_KEY"
    )
    """Optional env-var fallback. The primary way to configure this key is the Settings
    → Providers UI (backend-stored in `ProviderConfiguration`, per CLAUDE.md §6/Phase 3
    §6) — this only matters if no key has been saved there yet."""

    @property
    def allowed_origins(self) -> list[str]:
        return [origin.strip() for origin in self.allowed_origins_csv.split(",") if origin.strip()]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
