"""Application settings (Slice 3).

Secrets come from the environment only; nothing secret is ever logged or
returned in responses. JWT verification supports both Supabase JWKS (RS256/ES256)
and the legacy shared-secret HS256 mode; tests use the HS256 path.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    environment: str = "local"
    log_level: str = "INFO"

    # Database (Supabase DATABASE_URL, postgres role).
    database_url: str = "host=localhost port=54329 dbname=vsuraksha_test user=postgres"
    db_pool_min: int = 1
    db_pool_max: int = 8

    # Auth: Supabase project.
    supabase_url: str = ""
    supabase_jwt_secret: str = ""  # legacy HS256 mode
    jwt_issuer: str = ""
    jwt_audience: str = "authenticated"
    jwt_algorithms: str = "HS256"  # comma-separated, e.g. "RS256,ES256"

    # Storage (service role — server only).
    supabase_service_role_key: str = ""

    # Abuse controls (requests per minute per principal on sensitive routes).
    rate_limit_report_per_minute: int = 10
    rate_limit_quiz_per_minute: int = 20

    # Hybrid AI Gateway (local deterministic/NLP default + optional external LLM API).
    ai_provider_url: str = ""
    ai_provider_api_key: str = ""
    ai_model_name: str = "gpt-4o-mini"
    ai_timeout_seconds: float = 8.0
    ai_max_external_calls_per_day: int = 200

    # Cyber Lab Isolated Container Sandbox (never runs untrusted code on main server).
    lab_enable_container_sandbox: bool = False
    lab_sandbox_image: str = "alpine:3.20"
    lab_sandbox_timeout_seconds: int = 10

    # Background transactional outbox & notification worker loop.
    enable_background_worker: bool = False

    # Comma-separated CORS origins (api-contract §15). Never "*".
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    @property
    def jwks_url(self) -> str:
        if self.supabase_url:
            return f"{self.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        return ""

    @property
    def jwt_algorithm_list(self) -> list[str]:
        return [a.strip() for a in self.jwt_algorithms.split(",") if a.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
