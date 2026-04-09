# tests/unit/test_config.py
from app.core.config import Settings


def test_settings_loads_defaults():
    s = Settings()
    assert s.JWT_ALGORITHM == "HS256"
    assert s.MAX_TOKENS_PER_FLOW == 50000
    assert s.LLM_CACHE_TTL_SEC == 86400


def test_openai_api_key_empty_by_default(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    s = Settings(_env_file=None)
    assert s.OPENAI_API_KEY == ""


def test_allowed_origins_not_wildcard_by_default():
    s = Settings(_env_file=None)
    assert "*" not in s.ALLOWED_ORIGINS
