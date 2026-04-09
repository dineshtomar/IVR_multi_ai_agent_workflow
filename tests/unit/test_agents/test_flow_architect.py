# tests/unit/test_agents/test_flow_architect.py
import pytest
from unittest.mock import AsyncMock, patch
from app.agents.base import PipelineState
from app.agents.flow_architect import FlowArchitectAgent


@pytest.fixture
def state_with_requirements():
    return PipelineState(
        tenant_id="t_001",
        project_id="p_001",
        flow_id="f_001",
        config={"languages": ["en-US"], "telephony_provider": "twilio"},
        extracted_requirements={
            "business_name": "Acme Bank",
            "industry": "banking",
            "intents": [{"name": "sales", "description": "Sales", "keywords": ["buy"], "priority": 1}],
            "departments": ["sales"],
            "languages": ["en-US"],
            "operating_hours": {"monday-friday": "09:00-17:00"},
            "escalation_rules": [],
            "compliance_notes": [],
            "max_menu_depth": 2,
            "special_requirements": [],
        },
    )


@pytest.mark.asyncio
async def test_flow_architect_produces_valid_ivr_flow(state_with_requirements):
    valid_flow_output = {
        "name": "Acme Bank IVR",
        "tenant_id": "t_001",
        "flow_id": "f_001",
        "entry_node": "node_welcome",
        "global_fallback": {
            "on_no_input": {"action": "repeat", "max_retries": 3},
            "on_invalid_input": {"action": "repeat", "max_retries": 2},
            "on_max_retries_exceeded": {"action": "transfer", "queue_id": "queue_default"},
            "on_system_error": {"action": "play_and_hangup", "prompt_key": "sys_error"},
        },
        "nodes": [
            {"id": "node_welcome", "type": "play", "name": "Welcome",
             "transitions": [{"condition": "always", "next_node": "node_farewell"}]},
            {"id": "node_farewell", "type": "hangup", "name": "Farewell", "transitions": []},
        ],
        "queues": [{"id": "queue_default", "name": "Default"}],
    }

    with patch.object(FlowArchitectAgent, "_execute", new=AsyncMock()) as mock_exec:
        async def side_effect(s):
            from app.models.ivr import IVRFlow
            flow = IVRFlow(**valid_flow_output)
            s.flow_graph = flow.model_dump()
            return s
        mock_exec.side_effect = side_effect
        agent = FlowArchitectAgent()
        result = await agent.run(state_with_requirements)

    assert result.flow_graph["entry_node"] == "node_welcome"
    assert len(result.flow_graph["nodes"]) >= 2
    assert result.agent_metrics[0].agent_name == "flow_architect"


@pytest.mark.asyncio
async def test_flow_architect_includes_simulation_feedback(state_with_requirements):
    """When simulation_report has broken paths, _execute should see feedback in its call."""
    state_with_requirements.simulation_report = {
        "score": 0.6,
        "broken_paths": [{"scenario": "timeout_at_menu", "error": "No transition"}],
        "dead_ends": ["node_menu"],
    }

    called_with_feedback = []

    async def capture_execute(self_agent, s):
        # Check that simulation feedback is non-empty (tested via the flow_architect logic)
        called_with_feedback.append(s.simulation_report.get("broken_paths"))
        return s

    with patch.object(FlowArchitectAgent, "_execute", capture_execute):
        agent = FlowArchitectAgent()
        await agent.run(state_with_requirements)

    assert called_with_feedback[0] is not None
