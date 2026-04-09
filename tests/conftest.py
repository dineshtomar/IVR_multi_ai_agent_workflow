import os
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.core.config import Settings


@pytest.fixture(autouse=True, scope="session")
def set_test_env():
    """Ensure required env vars are present so agents can be instantiated in tests."""
    os.environ.setdefault("OPENAI_API_KEY", "sk-test-placeholder")
    os.environ.setdefault("JWT_SECRET", "test-secret-min-32-chars-xxxxxxxxx")


@pytest.fixture
def test_settings(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("JWT_SECRET", "test-secret-min-32-chars-xxxxxxxxx")
    return Settings()


@pytest.fixture
def mock_llm():
    """Returns a mock LangChain ChatModel whose ainvoke returns an AIMessage."""
    from langchain_core.messages import AIMessage
    llm = MagicMock()
    llm.ainvoke = AsyncMock(return_value=AIMessage(content='{"mock": "response"}'))
    return llm
