from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any
import time
import logging
from langchain_openai import ChatOpenAI
from langchain_core.language_models import BaseChatModel

logger = logging.getLogger(__name__)


@dataclass
class AgentRunMetrics:
    agent_name: str
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    latency_ms: int = 0
    success: bool = True
    error: str | None = None


@dataclass
class PipelineState:
    raw_input: str = ""
    input_type: str = "prompt"
    extracted_text: str = ""
    tenant_id: str = ""
    project_id: str = ""
    flow_id: str = ""
    config: dict[str, Any] = field(default_factory=dict)
    extracted_requirements: dict[str, Any] = field(default_factory=dict)
    flow_graph: dict[str, Any] = field(default_factory=dict)
    enriched_prompts: dict[str, Any] = field(default_factory=dict)
    routing_matrix: dict[str, Any] = field(default_factory=dict)
    simulation_report: dict[str, Any] = field(default_factory=dict)
    deployment_config: dict[str, Any] = field(default_factory=dict)
    agent_metrics: list[AgentRunMetrics] = field(default_factory=list)
    iteration: int = 0
    errors: list[str] = field(default_factory=list)


class BaseAgent(ABC):
    name: str = "base_agent"
    model_name: str = "gpt-4o-mini"

    def __init__(self, model: BaseChatModel | None = None):
        self.llm = model or ChatOpenAI(
            model=self.model_name,
            temperature=0.1,
            max_retries=3,
        )

    async def run(self, state: PipelineState) -> PipelineState:
        start = time.monotonic()
        metrics = AgentRunMetrics(agent_name=self.name, model=self.model_name)
        try:
            logger.info("[%s] Starting | flow=%s iter=%d", self.name, state.flow_id, state.iteration)
            state = await self._execute(state)
            metrics.success = True
        except Exception as exc:
            metrics.success = False
            metrics.error = str(exc)
            state.errors.append(f"{self.name}: {exc}")
            logger.error("[%s] Failed: %s", self.name, exc, exc_info=True)
            raise
        finally:
            metrics.latency_ms = int((time.monotonic() - start) * 1000)
            state.agent_metrics.append(metrics)
        return state

    @abstractmethod
    async def _execute(self, state: PipelineState) -> PipelineState: ...
