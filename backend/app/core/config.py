"""Application settings. Only non-secret operational configuration lives here.

Secrets (DATABASE_URL, SUPABASE_SERVICE_ROLE_KEY, signing keys) are loaded from
the environment in the modules that need them and are never logged or returned
in responses. See docs/decision-register.md D-007 for the environment strategy.
"""

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "local"
    log_level: str = "INFO"


settings = Settings()
