"""Application settings, loaded from environment variables only (no hardcoded secrets)."""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(ROOT / ".env"), extra="ignore")

    app_env: str = "development"
    database_url: str = f"sqlite:///{ROOT}/data/swissbuild.db"
    secret_key: str = "dev-only-insecure-key"
    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-5-5"
    ai_external_processing_approved: bool = False
    ms_tenant_id: str = ""
    ms_client_id: str = ""
    ms_client_secret: str = ""
    data_retention_days: int = 365
    reports_dir: str = str(ROOT / "data" / "reports")
    exports_dir: str = str(ROOT / "data" / "exports")
    inbox_dir: str = str(ROOT / "data" / "inbox")

    @property
    def claude_configured(self) -> bool:
        return bool(self.anthropic_api_key)

    @property
    def m365_configured(self) -> bool:
        return all([self.ms_tenant_id, self.ms_client_id, self.ms_client_secret])


@lru_cache
def get_settings() -> Settings:
    return Settings()
