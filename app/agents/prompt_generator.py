import copy
import json
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from .base import BaseAgent, PipelineState

_PROMPT_GEN_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert IVR voice prompt writer.
Generate professional, concise voice prompts for each IVR node in each requested language.
Return ONLY valid JSON with structure:
{{"node_id": {{"language_code": {{"text": "...", "ssml": null, "voice": "Joanna"}}}}}}
Keep menu prompts under 20 words. Use natural, friendly language."""),
    ("human", """Flow nodes: {nodes}
Languages: {languages}
Business: {business_name} ({industry})
Generate prompts for ALL nodes in ALL languages."""),
])


class PromptGeneratorAgent(BaseAgent):
    name = "prompt_generator"
    model_name = "gpt-4o-mini"

    def __init__(self):
        super().__init__()
        self.chain = _PROMPT_GEN_PROMPT | self.llm | JsonOutputParser()

    async def _execute(self, state: PipelineState) -> PipelineState:
        if not state.flow_graph or not state.flow_graph.get("nodes"):
            raise ValueError("PromptGeneratorAgent requires a populated flow_graph with nodes")
        req = state.extracted_requirements
        nodes = [
            {"id": n["id"], "type": n["type"], "name": n["name"]}
            for n in state.flow_graph.get("nodes", [])
        ]
        languages = state.config.get("languages", ["en-US"])

        result = await self.chain.ainvoke({
            "nodes": json.dumps(nodes),
            "languages": ", ".join(languages),
            "business_name": req.get("business_name", ""),
            "industry": req.get("industry", ""),
        })

        if not isinstance(result, dict):
            raise ValueError(f"PromptGeneratorAgent: LLM returned {type(result).__name__}, expected dict")

        # Merge generated prompts into flow_graph nodes
        flow = state.flow_graph
        for node in flow.get("nodes", []):
            if node["id"] in result:
                node["prompts"] = result[node["id"]]
        state.flow_graph = flow
        state.enriched_prompts = copy.deepcopy(result)
        return state
