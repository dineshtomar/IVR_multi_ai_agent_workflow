import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from .base import BaseAgent, PipelineState
from app.models.ivr import IVRFlow

_ROUTING_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an IVR routing logic expert.
Review the IVR flow and enhance transitions with:
1. Escalation paths when max_retries_exceeded
2. After-hours routing (if operating_hours defined, add a node that checks time and routes)
3. Overflow queue assignments for transfer nodes
4. Failover routes so every transfer has an on_max_wait path

Return the COMPLETE updated flow JSON. No markdown, no explanation."""),
    ("human", """Current flow JSON:
{flow}

Escalation rules: {escalation_rules}
Operating hours: {operating_hours}
Departments: {departments}"""),
])


class RoutingLogicAgent(BaseAgent):
    name = "routing_logic"
    model_name = "gpt-4o-mini"

    def __init__(self):
        super().__init__()
        self.chain = _ROUTING_PROMPT | self.llm | JsonOutputParser()

    async def _execute(self, state: PipelineState) -> PipelineState:
        req = state.extracted_requirements
        flow_json = json.dumps(state.flow_graph)
        if len(flow_json) > 80_000:
            raise ValueError(
                f"RoutingLogicAgent: flow_graph is too large ({len(flow_json)} chars) for LLM context"
            )
        result = await self.chain.ainvoke({
            "flow": flow_json,
            "escalation_rules": json.dumps(req.get("escalation_rules", [])),
            "operating_hours": json.dumps(req.get("operating_hours", {})),
            "departments": json.dumps(req.get("departments", [])),
        })

        if not isinstance(result, dict):
            raise ValueError(f"RoutingLogicAgent: LLM returned {type(result).__name__}, expected dict")

        result["flow_id"] = state.flow_id
        result["tenant_id"] = state.tenant_id
        validated = IVRFlow(**result)
        prior_node_count = len((state.flow_graph or {}).get("nodes", []))
        new_flow = validated.model_dump()
        if prior_node_count > 0 and len(new_flow.get("nodes", [])) < prior_node_count:
            raise ValueError(
                f"RoutingLogicAgent: LLM returned fewer nodes ({len(new_flow.get('nodes', []))}) "
                f"than input flow ({prior_node_count}). Possible truncation."
            )
        state.flow_graph = new_flow
        state.routing_matrix = {
            "escalation_paths": req.get("escalation_rules", []),
            "operating_hours": req.get("operating_hours", {}),
        }
        return state
