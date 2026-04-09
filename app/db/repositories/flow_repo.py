from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.db.models import Flow
import uuid as _uuid


class FlowRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, project_id: UUID, tenant_id: str,
                     name: str, status: str = "draft") -> Flow:
        flow = Flow(
            id=_uuid.uuid4(),
            project_id=project_id,
            tenant_id=tenant_id,
            name=name,
            status=status,
            flow_config={},
            generation_meta={},
        )
        self.db.add(flow)
        await self.db.commit()
        await self.db.refresh(flow)
        return flow

    async def get(self, flow_id: UUID | str, tenant_id: str | None = None) -> Flow | None:
        stmt = select(Flow).where(Flow.id == str(flow_id))
        if tenant_id:
            stmt = stmt.where(Flow.tenant_id == tenant_id)
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def update(self, flow_id: UUID | str, data: dict) -> None:
        stmt = update(Flow).where(Flow.id == str(flow_id)).values(**data)
        await self.db.execute(stmt)
        await self.db.commit()

    async def mark_deployed(self, flow_id: UUID | str, deploy_result: dict) -> None:
        from datetime import datetime, timezone
        await self.update(flow_id, {
            "status": "deployed",
            "deployed_to": deploy_result.get("provider"),
            "external_flow_id": deploy_result.get("external_flow_id"),
            "deployed_at": datetime.now(timezone.utc),
        })
