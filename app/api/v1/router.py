from fastapi import APIRouter
from app.api.v1.routes import flows, sow, webhooks

api_router = APIRouter()
api_router.include_router(flows.router)
api_router.include_router(sow.router)
api_router.include_router(webhooks.router)
