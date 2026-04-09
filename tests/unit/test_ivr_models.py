# tests/unit/test_ivr_models.py
import pytest
from pydantic import ValidationError
from app.models.ivr import IVRFlow, IVRNode, NodeType, TransitionCondition


def minimal_flow() -> dict:
    return {
        "name": "Test IVR",
        "tenant_id": "t_001",
        "entry_node": "node_welcome",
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
                "transitions": [{"condition": "always", "next_node": None, "action": "hangup"}],
            }
        ],
    }


def test_valid_minimal_flow():
    flow = IVRFlow(**minimal_flow())
    assert flow.name == "Test IVR"
    assert flow.entry_node == "node_welcome"
    assert len(flow.nodes) == 1


def test_invalid_entry_node_raises():
    data = minimal_flow()
    data["entry_node"] = "node_nonexistent"
    with pytest.raises(ValidationError, match="entry_node"):
        IVRFlow(**data)


def test_transition_to_unknown_node_raises():
    data = minimal_flow()
    data["nodes"][0]["transitions"][0]["next_node"] = "node_ghost"
    with pytest.raises(ValidationError, match="unknown node"):
        IVRFlow(**data)


def test_menu_node_requires_input():
    data = minimal_flow()
    data["nodes"].append({
        "id": "node_menu",
        "type": "menu",
        "name": "Main Menu",
        "transitions": [{"condition": "always", "action": "hangup"}],
    })
    with pytest.raises(ValidationError, match="input config"):
        IVRFlow(**data)


def test_transfer_node_requires_queue():
    data = minimal_flow()
    data["nodes"].append({
        "id": "node_xfer",
        "type": "transfer",
        "name": "Transfer",
        "transitions": [],
    })
    with pytest.raises(ValidationError, match="queue_id"):
        IVRFlow(**data)


def test_invalid_condition_raises():
    with pytest.raises(ValidationError):
        TransitionCondition(condition="rm -rf /")


def test_valid_menu_with_input():
    data = minimal_flow()
    data["nodes"].append({
        "id": "node_menu",
        "type": "menu",
        "name": "Main Menu",
        "input": {"type": "dtmf", "max_digits": 1, "timeout_sec": 8},
        "transitions": [
            {"condition": "input == '1'", "next_node": "node_welcome"},
            {"condition": "no_input", "next_node": "node_welcome"},
            {"condition": "max_retries_exceeded", "next_node": "node_welcome"},
        ],
    })
    flow = IVRFlow(**data)
    menu = next(n for n in flow.nodes if n.id == "node_menu")
    assert menu.input is not None
    assert menu.input.max_digits == 1


def test_queue_referenced_by_transfer_must_exist():
    data = minimal_flow()
    data["nodes"].append({
        "id": "node_xfer",
        "type": "transfer",
        "name": "Transfer",
        "queue_id": "queue_sales",
        "transitions": [],
    })
    # queue_sales not in queues list — must raise
    with pytest.raises(ValidationError, match="unknown queue"):
        IVRFlow(**data)


def test_dynamic_condition_near_miss_raises():
    """input =1 (missing space) must be rejected."""
    with pytest.raises(ValidationError):
        TransitionCondition(condition="input =1")


def test_empty_nodes_list_raises():
    """A flow with no nodes cannot have a valid entry_node."""
    data = minimal_flow()
    data["nodes"] = []
    with pytest.raises(ValidationError, match="entry_node"):
        IVRFlow(**data)


def test_duplicate_node_ids_raises():
    """Two nodes with the same ID should be rejected."""
    data = minimal_flow()
    data["nodes"].append({
        "id": "node_welcome",   # duplicate of the existing node
        "type": "play",
        "name": "Duplicate",
        "transitions": [],
    })
    with pytest.raises(ValidationError, match="Duplicate node"):
        IVRFlow(**data)
