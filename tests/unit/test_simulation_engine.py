# tests/unit/test_simulation_engine.py
import pytest
import asyncio
from app.services.simulation_engine import SimulationEngine, SimScenario


def simple_flow() -> dict:
    return {
        "entry_node": "node_welcome",
        "settings": {"no_input_max_retries": 3, "invalid_input_max_retries": 2},
        "global_fallback": {
            "on_max_retries_exceeded": {"action": "transfer", "queue_id": "queue_default"}
        },
        "nodes": [
            {
                "id": "node_welcome",
                "type": "play",
                "transitions": [{"condition": "always", "next_node": "node_menu"}],
            },
            {
                "id": "node_menu",
                "type": "menu",
                "input": {"type": "dtmf", "max_digits": 1, "timeout_sec": 8},
                "transitions": [
                    {"condition": "input == '1'", "next_node": "node_transfer"},
                    {"condition": "no_input", "next_node": "node_menu", "retry": True},
                    {"condition": "max_retries_exceeded", "next_node": "node_transfer"},
                ],
            },
            {
                "id": "node_transfer",
                "type": "transfer",
                "queue_id": "queue_sales",
                "transitions": [{"condition": "agent_answered", "action": "end_ivr"}],
            },
        ],
        "queues": [{"id": "queue_sales", "name": "Sales"}],
    }


@pytest.mark.asyncio
async def test_happy_path_passes():
    engine = SimulationEngine(simple_flow())
    scenario = SimScenario(name="happy", inputs=["1"], expected_outcome="transfer")
    result = engine.simulate_scenario(scenario)
    assert result.passed is True
    assert result.outcome == "transfer"
    assert "node_welcome" in result.path_traversed
    assert "node_menu" in result.path_traversed


@pytest.mark.asyncio
async def test_timeout_escalates_to_transfer():
    engine = SimulationEngine(simple_flow())
    scenario = SimScenario(name="timeout", inputs=["timeout", "timeout", "timeout"], expected_outcome="transfer")
    result = engine.simulate_scenario(scenario)
    assert result.passed is True
    assert result.outcome == "transfer"


@pytest.mark.asyncio
async def test_run_returns_simulation_report():
    engine = SimulationEngine(simple_flow())
    report = await engine.run(auto_count=5)
    assert report.total >= 5
    assert 0 <= report.score <= 1.0
    assert isinstance(report.recommendations, list)


def test_unreachable_node_detected():
    flow = simple_flow()
    flow["nodes"].append({
        "id": "node_orphan",
        "type": "play",
        "transitions": [{"condition": "always", "action": "hangup"}],
    })
    engine = SimulationEngine(flow)
    report = asyncio.run(engine.run(auto_count=3))
    assert "node_orphan" in report.unreachable_nodes
