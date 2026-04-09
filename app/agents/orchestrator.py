import asyncio
import uuid
import logging
import copy
from .base import PipelineState
from .sow_parser import SOWParserAgent
from .flow_architect import FlowArchitectAgent
from .prompt_generator import PromptGeneratorAgent
from .routing_logic import RoutingLogicAgent
from .qa_simulator import QASimulatorAgent
from .deployment import DeploymentAgent

logger = logging.getLogger(__name__)
PASS_THRESHOLD = 0.85
MAX_ITERATIONS = 3


class IVRPipelineOrchestrator:
    def __init__(self):
        self.sow_parser = SOWParserAgent()
        self.flow_architect = FlowArchitectAgent()
        self.prompt_generator = PromptGeneratorAgent()
        self.routing_logic = RoutingLogicAgent()
        self.qa_simulator = QASimulatorAgent()
        self.deployment = DeploymentAgent()

    async def run(
        self,
        raw_input: str,
        tenant_id: str,
        project_id: str,
        config: dict,
        extracted_text: str = "",
    ) -> PipelineState:
        config = dict(config)  # don't mutate caller's dict
        state = PipelineState(
            raw_input=raw_input,
            extracted_text=extracted_text,
            tenant_id=tenant_id,
            project_id=project_id,
            flow_id=config.pop("flow_id", f"f_{uuid.uuid4().hex[:8]}"),
            config=config,
        )

        state = await self.sow_parser.run(state)

        for iteration in range(MAX_ITERATIONS):
            state.iteration = iteration
            logger.info(f"Pipeline iteration {iteration + 1}/{MAX_ITERATIONS}")
            state = await self.flow_architect.run(state)
            state = await self._run_parallel(state, [
                self.prompt_generator, self.routing_logic
            ])
            state = await self.qa_simulator.run(state)

            score = state.simulation_report.get("score", 0)
            logger.info(f"QA score: {score}")
            if score >= PASS_THRESHOLD:
                logger.info("Flow passed QA.")
                break
            if iteration == MAX_ITERATIONS - 1:
                logger.warning("Max iterations reached.")

        return state

    async def run_with_deployment(self, state: PipelineState, deploy_config: dict) -> PipelineState:
        state.config.update(deploy_config)
        return await self.deployment.run(state)

    async def _run_parallel(self, state: PipelineState, agents: list) -> PipelineState:
        tasks = [agent.run(copy.deepcopy(state)) for agent in agents]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        field_map = {"prompt_generator": "enriched_prompts", "routing_logic": "routing_matrix"}
        for agent, result in zip(agents, results):
            if isinstance(result, Exception):
                state.errors.append(f"{agent.name}: {result}")
                continue
            field = field_map.get(agent.name)
            if field and getattr(result, field):
                setattr(state, field, getattr(result, field))
            # routing_logic re-validates and may add routing nodes — merge its flow_graph
            if agent.name == "routing_logic" and result.flow_graph:
                state.flow_graph = result.flow_graph
            state.agent_metrics.extend(result.agent_metrics[-1:])
        # Re-inject enriched prompts into flow_graph nodes after routing_logic may have overwritten them
        if state.enriched_prompts and state.flow_graph:
            for node in state.flow_graph.get("nodes", []):
                node_id = node.get("id")
                if node_id and node_id in state.enriched_prompts:
                    node["prompts"] = state.enriched_prompts[node_id]
        return state
