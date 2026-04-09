import asyncio
import logging
from app.tasks.celery_app import celery_app

logger = logging.getLogger(__name__)


@celery_app.task(bind=True, max_retries=2, name="app.tasks.flow_tasks.generate_flow_task")
def generate_flow_task(self, flow_id: str, document_id: str | None,
                       prompt: str | None, tenant_id: str, project_id: str, config: dict):
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                _generate_flow_async(flow_id, document_id, prompt, tenant_id, project_id, config)
            )
        finally:
            loop.close()
    except Exception as exc:
        logger.error(f"generate_flow_task failed for {flow_id}: {exc}", exc_info=True)
        raise self.retry(exc=exc, countdown=30)


async def _generate_flow_async(flow_id, document_id, prompt, tenant_id, project_id, config):
    from app.db.session import AsyncSessionLocal
    from app.db.repositories.flow_repo import FlowRepository
    from app.agents.orchestrator import IVRPipelineOrchestrator

    async with AsyncSessionLocal() as db:
        repo = FlowRepository(db)
        extracted_text = ""
        if document_id:
            from app.services.document_processor import DocumentProcessor
            processor = DocumentProcessor()
            extracted_text = await processor.get_extracted_text(document_id)

        config["flow_id"] = flow_id
        orch = IVRPipelineOrchestrator()
        state = await orch.run(
            raw_input=prompt or "",
            tenant_id=tenant_id,
            project_id=project_id,
            config=config,
            extracted_text=extracted_text,
        )

        score = state.simulation_report.get("score", 0)
        await repo.update(flow_id, {
            "flow_config": state.flow_graph,
            "status": "valid" if score >= 0.85 else "needs_review",
            "quality_score": score,
            "generation_meta": {
                "iterations": state.iteration + 1,
                "agents_ran": [m.agent_name for m in state.agent_metrics],
                "errors": state.errors,
            },
        })
        return {"flow_id": flow_id, "score": score}


@celery_app.task(bind=True, max_retries=2, name="app.tasks.flow_tasks.simulate_flow_task")
def simulate_flow_task(self, flow_id: str, scenarios: list, auto_count: int = 20):
    try:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
        try:
            return loop.run_until_complete(
                _simulate_async(flow_id, scenarios, auto_count)
            )
        finally:
            loop.close()
    except Exception as exc:
        logger.error(f"simulate_flow_task failed for {flow_id}: {exc}", exc_info=True)
        raise self.retry(exc=exc, countdown=30)


async def _simulate_async(flow_id, scenarios, auto_count):
    from app.db.session import AsyncSessionLocal
    from app.db.repositories.flow_repo import FlowRepository
    from app.db.repositories.simulation_repo import SimulationRepository
    from app.services.simulation_engine import SimulationEngine, SimScenario

    async with AsyncSessionLocal() as db:
        flow_repo = FlowRepository(db)
        sim_repo = SimulationRepository(db)
        flow = await flow_repo.get(flow_id)
        if flow is None:
            raise ValueError(f"Flow {flow_id} not found in database")
        engine = SimulationEngine(flow.flow_config)
        custom = [SimScenario(**s) for s in scenarios]
        report = await engine.run(custom_scenarios=custom, auto_count=auto_count)
        sim = await sim_repo.create(flow_id=flow_id, report=report)
        await flow_repo.update(flow_id, {"quality_score": report.score})
        return {"simulation_id": str(sim.id), "score": report.score}
