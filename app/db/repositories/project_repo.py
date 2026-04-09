from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.db.models import Project
import uuid as _uuid


class ProjectRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def get(self, project_id: UUID | str, tenant_id: str | None = None) -> Project | None:
        stmt = select(Project).where(Project.id == str(project_id))
        result = await self.db.execute(stmt)
        return result.scalar_one_or_none()

    async def create(self, tenant_id: str, name: str) -> Project:
        project = Project(
            id=_uuid.uuid4(),
            tenant_id=tenant_id,
            name=name,
        )
        self.db.add(project)
        await self.db.commit()
        await self.db.refresh(project)
        return project
