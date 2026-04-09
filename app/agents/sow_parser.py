from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import JsonOutputParser
from .base import BaseAgent, PipelineState
from app.models.agents import ExtractedRequirements

_SOW_PARSER_PROMPT = ChatPromptTemplate.from_messages([
    ("system", """You are an expert business analyst specializing in IVR systems.
Extract structured requirements from the provided document or description.
Return ONLY valid JSON matching this exact schema — no markdown, no explanation:
{{
  "business_name": "string",
  "industry": "string",
  "intents": [{{"name": "snake_case", "description": "str", "keywords": ["str"], "priority": 1}}],
  "departments": ["string"],
  "languages": ["en-US"],
  "operating_hours": {{"monday-friday": "09:00-18:00"}},
  "escalation_rules": ["string"],
  "compliance_notes": ["string"],
  "max_menu_depth": 3,
  "special_requirements": ["string"]
}}"""),
    ("human", "Document:\n\n{input_text}"),
])

_MAX_INPUT_CHARS = 80_000
_TRUNCATION_KEEP = 40_000


class SOWParserAgent(BaseAgent):
    name = "sow_parser"
    model_name = "gpt-4o"

    def __init__(self):
        super().__init__()
        self.chain = _SOW_PARSER_PROMPT | self.llm | JsonOutputParser()

    async def _execute(self, state: PipelineState) -> PipelineState:
        input_text = (state.extracted_text or state.raw_input).strip()
        if not input_text:
            raise ValueError("No input text provided to SOW parser")

        if len(input_text) > _MAX_INPUT_CHARS:
            input_text = (
                input_text[:_TRUNCATION_KEEP]
                + "\n...[truncated]...\n"
                + input_text[-(_MAX_INPUT_CHARS - _TRUNCATION_KEEP) // 2:]
            )

        result = await self.chain.ainvoke({"input_text": input_text})
        requirements = ExtractedRequirements(**result)
        state.extracted_requirements = requirements.model_dump()
        return state
