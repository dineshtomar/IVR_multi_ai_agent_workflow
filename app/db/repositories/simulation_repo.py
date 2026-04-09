from uuid import UUID
import uuid as _uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.db.models import Simulation
from app.services.simulation_engine import SimulationReport


class SimulationRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, flow_id: str, report: SimulationReport) -> Simulation:
        sim = Simulation(
            id=_uuid.uuid4(),
            flow_id=flow_id,
            status="done",
            quality_score=report.score,
            total_scenarios=report.total,
            passed=report.passed,
            failed=report.failed,
            broken_paths=report.broken_paths,
            dead_ends=report.dead_ends,
            recommendations=report.recommendations,
            raw_report={
                "unreachable_nodes": report.unreachable_nodes,
                "score": report.score,
            },
        )
        self.db.add(sim)
        await self.db.commit()
        await self.db.refresh(sim)
        return sim
