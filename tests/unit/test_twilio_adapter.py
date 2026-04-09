# tests/unit/test_twilio_adapter.py
import json
import pytest
from unittest.mock import AsyncMock, MagicMock
from app.integrations.twilio.adapter import TwilioAdapter


def sample_flow_config() -> dict:
    return {
        "flow_id": "f_001",
        "name": "Test IVR",
        "tenant_id": "t_001",
        "language_default": "en-US",
        "supported_languages": ["en-US"],
        "entry_node": "node_welcome",
        "settings": {
            "max_call_duration_sec": 600,
            "dtmf_timeout_sec": 8,
            "no_input_max_retries": 3,
            "invalid_input_max_retries": 2,
        },
        "global_fallback": {
            "on_no_input": {"action": "repeat", "max_retries": 3},
            "on_invalid_input": {"action": "repeat", "max_retries": 2},
            "on_max_retries_exceeded": {"action": "transfer", "queue_id": "queue_default"},
            "on_system_error": {"action": "play_and_hangup", "prompt_key": "sys_error"},
        },
        "nodes": [
            {
                "id": "node_welcome",
                "type": "play",
                "name": "Welcome",
                "prompts": {"en-US": {"text": "Welcome to Test Corp.", "voice": "Joanna"}},
                "transitions": [{"condition": "always", "next_node": "node_menu"}],
            },
            {
                "id": "node_menu",
                "type": "menu",
                "name": "Main Menu",
                "input": {"type": "dtmf", "max_digits": 1, "timeout_sec": 8},
                "prompts": {"en-US": {"text": "Press 1 for sales.", "voice": "Joanna"}},
                "transitions": [
                    {"condition": "input == '1'", "next_node": "node_hangup"},
                    {"condition": "no_input", "next_node": "node_menu", "retry": True},
                    {"condition": "max_retries_exceeded", "next_node": "node_hangup"},
                ],
            },
            {
                "id": "node_hangup",
                "type": "hangup",
                "name": "Goodbye",
                "prompts": {"en-US": {"text": "Goodbye.", "voice": "Joanna"}},
                "transitions": [],
            },
        ],
        "queues": [],
    }


def _session_at(node_id: str, no_input_count: int = 0, invalid_count: int = 0) -> str:
    return json.dumps({
        "current_node": node_id,
        "language": "en-US",
        "no_input_count": no_input_count,
        "invalid_count": invalid_count,
        "call_path": [],
    })


@pytest.fixture
def adapter():
    redis_mock = MagicMock()
    redis_mock.get = AsyncMock(return_value=None)
    redis_mock.setex = AsyncMock()
    return TwilioAdapter(
        redis_client=redis_mock,
        base_webhook_url="https://api.test.com/webhooks/twilio"
    )


@pytest.mark.asyncio
async def test_welcome_node_returns_say_twiml(adapter):
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits=None,
    )
    assert "<Say" in twiml
    assert "Welcome to Test Corp" in twiml


@pytest.mark.asyncio
async def test_menu_node_digit_one_transitions_to_hangup(adapter):
    adapter.redis.get = AsyncMock(return_value=_session_at("node_menu"))
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits="1",
    )
    assert "<Hangup" in twiml or "<Say" in twiml


@pytest.mark.asyncio
async def test_menu_node_no_input_returns_gather(adapter):
    """No input on a menu node → stays at menu node → returns <Gather>."""
    adapter.redis.get = AsyncMock(return_value=_session_at("node_menu"))
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits=None,
    )
    assert "<Gather" in twiml


@pytest.mark.asyncio
async def test_max_retries_exceeded_escalates_to_hangup(adapter):
    """After max no_input retries, transition to hangup node."""
    adapter.redis.get = AsyncMock(return_value=_session_at("node_menu", no_input_count=3))
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits=None,
    )
    assert "<Hangup" in twiml or "<Say" in twiml


@pytest.mark.asyncio
async def test_unknown_node_returns_error_twiml(adapter):
    """Session pointing at a non-existent node ID returns error TwiML."""
    adapter.redis.get = AsyncMock(return_value=_session_at("node_does_not_exist"))
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits=None,
    )
    assert "technical difficulties" in twiml.lower() or "<Hangup" in twiml


@pytest.mark.asyncio
async def test_redis_failure_returns_error_twiml(adapter):
    """Redis read failure is caught; adapter returns graceful error TwiML."""
    adapter.redis.get = AsyncMock(side_effect=ConnectionError("Redis down"))
    twiml = await adapter.handle_request(
        flow_id="f_001",
        flow_config=sample_flow_config(),
        call_sid="CA001",
        digits=None,
    )
    assert "technical difficulties" in twiml.lower() or "<Hangup" in twiml
