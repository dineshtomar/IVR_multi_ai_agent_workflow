import pytest
from unittest.mock import AsyncMock, patch
from app.agents.orchestrator import IVRPipelineOrchestrator
from app.agents.base import PipelineState


@pytest.mark.asyncio
async def test_orchestrator_runs_all_stages():
    with patch.dict("os.environ", {"OPENAI_API_KEY": "test-key"}):
        orch = IVRPipelineOrchestrator()

    async def pass_through(state):
        return state

    for agent_attr in ["sow_parser", "flow_architect", "prompt_generator",
                        "routing_logic", "qa_simulator"]:
        agent = getattr(orch, agent_attr)
        agent.run = AsyncMock(side_effect=pass_through)

    # QA simulator sets score above threshold
    async def qa_with_score(state):
        state.simulation_report = {"score": 0.95, "broken_paths": [], "dead_ends": []}
        return state

    orch.qa_simulator.run = AsyncMock(side_effect=qa_with_score)

    state = await orch.run(
        raw_input="Build an IVR for Test Corp",
        tenant_id="t_001",
        project_id="p_001",
        config={"languages": ["en-US"], "telephony_provider": "twilio"},
    )

    assert state.simulation_report["score"] == 0.95
    assert state.iteration == 0  # Passed on first iteration
    orch.sow_parser.run.assert_called_once()
    orch.flow_architect.run.assert_called_once()
    orch.qa_simulator.run.assert_called_once()
