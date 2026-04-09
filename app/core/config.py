from pydantic_settings import BaseSettings
from pydantic import field_validator
from functools import lru_cache
import warnings


class Settings(BaseSettings):
    DEBUG: bool = False
    DATABASE_URL: str = "postgresql+asyncpg://ivr:ivr@localhost:5432/ivr_platform"
    REDIS_URL: str = "redis://localhost:6379/0"
    S3_BUCKET: str = "ivr-platform-docs"
    OPENAI_API_KEY: str = ""
    OPENAI_ORG_ID: str = ""
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    JWT_SECRET: str = "dev-secret-change-in-production"
    JWT_ALGORITHM: str = "HS256"
    JWT_EXPIRE_MINUTES: int = 60
    ALLOWED_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:3001", "http://localhost:8000"]
    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"
    WEBHOOK_BASE_URL: str = "https://api.example.com"
    MAX_TOKENS_PER_FLOW: int = 50000
    LLM_CACHE_TTL_SEC: int = 86400

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8", "extra": "ignore"}

    @field_validator("JWT_SECRET")
    @classmethod
    def warn_weak_jwt_secret(cls, v: str) -> str:
        if v == "dev-secret-change-in-production":
            warnings.warn(
                "JWT_SECRET is using the insecure default. Set a strong secret in production.",
                stacklevel=2,
            )
        return v


@lru_cache
def get_settings() -> Settings:
    return Settings()


# Module-level singleton for use in non-test code.
# In tests, construct Settings() directly to avoid lru_cache isolation issues.
settings = get_settings()
