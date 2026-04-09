from urllib.parse import quote
from .base import BaseAgent, PipelineState
from app.models.ivr import IVRFlow


class DeploymentAgent(BaseAgent):
    name = "deployment"
    model_name = "none"

    def __init__(self):
        # No LLM needed
        self.llm = None

    async def run(self, state: PipelineState) -> PipelineState:
        import time
        from app.agents.base import AgentRunMetrics
        start = time.monotonic()
        metrics = AgentRunMetrics(agent_name=self.name, model="none")
        try:
            state = await self._execute(state)
            metrics.success = True
        except Exception as exc:
            metrics.success = False
            metrics.error = str(exc)
            state.errors.append(f"{self.name}: {exc}")
            raise
        finally:
            metrics.latency_ms = int((time.monotonic() - start) * 1000)
            state.agent_metrics.append(metrics)
        return state

    async def _execute(self, state: PipelineState) -> PipelineState:
        provider = state.config.get("telephony_provider", "twilio")
        flow = IVRFlow(**state.flow_graph)

        if provider == "twilio":
            config = self._build_twilio_config(flow, state)
        else:
            config = self._build_generic_config(flow)

        state.deployment_config = config
        return state

    def _build_twilio_config(self, flow: IVRFlow, state: PipelineState) -> dict:
        base_url = state.config.get("webhook_base_url", "https://api.example.com").rstrip("/")
        return {
            "provider": "twilio",
            "flow_id": flow.flow_id,
            "webhook_url": f"{base_url}/webhooks/twilio/{quote(str(flow.flow_id), safe='')}",
            "http_method": "POST",
            "node_count": len(flow.nodes),
            "queue_count": len(flow.queues),
            "languages": flow.supported_languages,
            "twiml_version": "2.0",
            "ready_to_deploy": True,
        }

    def _build_generic_config(self, flow: IVRFlow) -> dict:
        return {
            "provider": "generic",
            "flow_id": flow.flow_id,
            "flow_json": flow.model_dump(),
            "ready_to_deploy": True,
        }
