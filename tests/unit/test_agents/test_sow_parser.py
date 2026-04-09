# tests/unit/test_agents/test_sow_parser.py
import pytest
from unittest.mock import AsyncMock, patch
from app.agents.base import PipelineState, AgentRunMetrics
from app.agents.sow_parser import SOWParserAgent


@pytest.fixture
def state():
    return PipelineState(
        raw_input="Build an IVR for Acme Bank with sales, support, and loan departments.",
        tenant_id="t_001",
        project_id="p_001",
        flow_id="f_001",
        config={"languages": ["en-US"]},
    )


@pytest.mark.asyncio
async def test_sow_parser_populates_extracted_requirements(state):
    mock_response = {
        "business_name": "Acme Bank",
        "industry": "banking",
        "intents": [
            {"name": "sales", "description": "Sales inquiries", "keywords": ["buy"], "priority": 1},
        ],
        "departments": ["sales"],
        "languages": ["en-US"],
        "operating_hours": {"monday-friday": "09:00-17:00"},
        "escalation_rules": [],
        "compliance_notes": [],
        "max_menu_depth": 2,
        "special_requirements": [],
    }
    with patch.object(SOWParserAgent, "_execute", new=AsyncMock()) as mock_exec:
        async def side_effect(s):
            s.extracted_requirements = mock_response
            return s
        mock_exec.side_effect = side_effect

        agent = SOWParserAgent()
        result = await agent.run(state)

    assert result.extracted_requirements["business_name"] == "Acme Bank"
    assert len(result.agent_metrics) == 1
    assert result.agent_metrics[0].agent_name == "sow_parser"
    assert result.agent_metrics[0].success is True


@pytest.mark.asyncio
async def test_sow_parser_records_latency(state):
    with patch.object(SOWParserAgent, "_execute", new=AsyncMock()) as mock_exec:
        async def side_effect(s):
            return s
        mock_exec.side_effect = side_effect
        agent = SOWParserAgent()
        result = await agent.run(state)
    assert result.agent_metrics[0].latency_ms >= 0


@pytest.mark.asyncio
async def test_sow_parser_fails_on_empty_input(state):
    state.raw_input = ""
    state.extracted_text = ""
    agent = SOWParserAgent()
    with pytest.raises(ValueError, match="No input text"):
        await agent._execute(state)


@pytest.mark.asyncio
async def test_sow_parser_marks_failure_on_exception(state):
    with patch.object(SOWParserAgent, "_execute", side_effect=RuntimeError("LLM timeout")):
        agent = SOWParserAgent()
        with pytest.raises(RuntimeError):
            await agent.run(state)
    # errors list should contain the exception message
    assert any("LLM timeout" in e for e in state.errors)
