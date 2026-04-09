from fastapi import APIRouter, Depends, HTTPException
from uuid import UUID
from app.api.dependencies import get_db, get_current_tenant
from app.core.config import settings
from app.db.repositories.flow_repo import FlowRepository
from app.models.api import (
    GenerateFlowRequest, GenerateFlowResponse,
    SimulateRequest, DeployRequest, FlowResponse,
)
from app.tasks.flow_tasks import generate_flow_task, simulate_flow_task

router = APIRouter(prefix="/flows", tags=["flows"])


@router.post("/generate", response_model=GenerateFlowResponse, status_code=202)
async def generate_flow(
    req: GenerateFlowRequest,
    tenant=Depends(get_current_tenant),
    db=Depends(get_db),
):
    repo = FlowRepository(db)
    flow = await repo.create(
        project_id=req.project_id,
        tenant_id=str(tenant.id),
        name=f"Flow-{req.project_id}",
        status="generating",
    )
    task = generate_flow_task.apply_async(kwargs={
        "flow_id": str(flow.id),
        "document_id": str(req.document_id) if req.document_id else None,
        "prompt": req.prompt,
        "tenant_id": str(tenant.id),
        "project_id": str(req.project_id),
        "config": req.config.model_dump(),
    })
    return GenerateFlowResponse(
        flow_id=str(flow.id),
        task_id=task.id,
        status="generating",
        estimated_completion_sec=45,
        poll_url=f"/api/v1/flows/{flow.id}",
    )


@router.get("/{flow_id}", response_model=FlowResponse)
async def get_flow(flow_id: UUID, tenant=Depends(get_current_tenant), db=Depends(get_db)):
    repo = FlowRepository(db)
    flow = await repo.get(flow_id, tenant_id=str(tenant.id))
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    return FlowResponse(
        flow_id=str(flow.id),
        status=flow.status,
        quality_score=float(flow.quality_score) if flow.quality_score else None,
        version=flow.version,
        generation_meta=flow.generation_meta or {},
        config=flow.flow_config or {},
    )


@router.post("/{flow_id}/simulate", status_code=202)
async def simulate_flow(
    flow_id: UUID, req: SimulateRequest,
    tenant=Depends(get_current_tenant), db=Depends(get_db),
):
    repo = FlowRepository(db)
    flow = await repo.get(flow_id, tenant_id=str(tenant.id))
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    task = simulate_flow_task.apply_async(kwargs={
        "flow_id": str(flow_id),
        "scenarios": [s.model_dump() for s in (req.scenarios or [])],
        "auto_count": req.num_auto_scenarios,
    })
    return {"simulation_task_id": task.id, "status": "running"}


@router.post("/{flow_id}/deploy")
async def deploy_flow(
    flow_id: UUID, req: DeployRequest,
    tenant=Depends(get_current_tenant), db=Depends(get_db),
):
    repo = FlowRepository(db)
    flow = await repo.get(flow_id, tenant_id=str(tenant.id))
    if not flow:
        raise HTTPException(status_code=404, detail="Flow not found")
    if flow.quality_score and float(flow.quality_score) < 0.85:
        raise HTTPException(
            status_code=422,
            detail=f"Quality score {flow.quality_score} below threshold 0.85"
        )
    result = {
        "provider": req.provider,
        "phone_number": req.phone_number,
        "webhook_url": f"{settings.WEBHOOK_BASE_URL}/webhooks/{req.provider}/{flow_id}",
        "external_flow_id": f"AP{str(flow_id)[:8]}",
        "status": "deployed",
    }
    await repo.mark_deployed(flow_id, result)
    return result
