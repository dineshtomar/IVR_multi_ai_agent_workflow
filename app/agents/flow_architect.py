import copy
import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from .base import BaseAgent, PipelineState
from app.models.ivr import IVRFlow

_FLOW_ARCHITECT_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert IVR flow architect. Design a complete, production-ready IVR flow.

RULES:
1. Every node must have at least one transition
2. Menu nodes must handle: valid input, no_input, invalid_input, max_retries_exceeded
3. No dead ends — all paths end in transfer, voicemail, or hangup node
4. Maximum menu depth: {max_menu_depth}
5. Always include: node_welcome (type=play), node_main_menu (type=menu), node_farewell (type=hangup)
6. Node IDs: node_<descriptive_name>. Queue IDs: queue_<department>
7. Transfer nodes need a queue_id that exists in the queues array

SIMULATION FEEDBACK (fix if present):
{simulation_feedback}

Return ONLY valid JSON — no markdown fences, no explanation."""),
    ("human", """Business requirements:
{requirements}

Languages: {languages}
Max menu depth: {max_menu_depth}
Telephony provider: {provider}

Generate the complete IVR flow JSON now."""),
])

_DEFAULT_FALLBACK = {
    "on_no_input": {"action": "repeat", "max_retries": 3},
    "on_invalid_input": {"action": "repeat", "max_retries": 2},
    "on_max_retries_exceeded": {"action": "transfer", "queue_id": "queue_default"},
    "on_system_error": {"action": "play_and_hangup", "prompt_key": "system_error"},
}


class FlowArchitectAgent(BaseAgent):
    name = "flow_architect"
    model_name = "gpt-4o"

    def __init__(self):
        super().__init__()
        self.chain = _FLOW_ARCHITECT_PROMPT | self.llm | JsonOutputParser()

    async def _execute(self, state: PipelineState) -> PipelineState:
        state.flow_graph = {}
        req = state.extracted_requirements
        config = state.config

        simulation_feedback = "None — first iteration."
        if state.simulation_report:
            broken = state.simulation_report.get("broken_paths", [])
            dead_ends = state.simulation_report.get("dead_ends", [])
            if broken or dead_ends:
                simulation_feedback = json.dumps(
                    {"broken_paths": broken, "dead_ends": dead_ends}, indent=2
                )

        raw_flow = await self.chain.ainvoke({
            "requirements": json.dumps(req, indent=2),
            "languages": ", ".join(config.get("languages", ["en-US"])),
            "max_menu_depth": req.get("max_menu_depth", 3),
            "provider": config.get("telephony_provider", "twilio"),
            "simulation_feedback": simulation_feedback,
        })

        if not isinstance(raw_flow, dict):
            raise ValueError(f"FlowArchitectAgent: LLM returned {type(raw_flow).__name__}, expected dict")

        raw_flow["flow_id"] = state.flow_id
        raw_flow["tenant_id"] = state.tenant_id
        raw_flow.setdefault("global_fallback", copy.deepcopy(_DEFAULT_FALLBACK))

        validated = IVRFlow(**raw_flow)
        state.flow_graph = validated.model_dump()
        return state
