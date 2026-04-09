from .base import BaseAgent, PipelineState
from app.services.simulation_engine import SimulationEngine


class QASimulatorAgent(BaseAgent):
    name = "qa_simulator"
    model_name = "none"  # No LLM used

    def __init__(self):
        # Intentionally skip BaseAgent.__init__; this agent uses no LLM.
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
        engine = SimulationEngine(state.flow_graph)
        report = await engine.run(auto_count=20)
        state.simulation_report = {
            "score": report.score,
            "total": report.total,
            "passed": report.passed,
            "failed": report.failed,
            "dead_ends": report.dead_ends,
            "broken_paths": report.broken_paths,
            "unreachable_nodes": report.unreachable_nodes,
            "recommendations": report.recommendations,
        }
        return state
