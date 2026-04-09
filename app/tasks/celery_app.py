from celery import Celery
from app.core.config import settings

celery_app = Celery(
    "ivr_platform",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.flow_tasks"],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_routes={
        "app.tasks.flow_tasks.generate_flow_task": {"queue": "flow_generation"},
        "app.tasks.flow_tasks.simulate_flow_task": {"queue": "simulation"},
        "app.tasks.flow_tasks.deploy_flow_task": {"queue": "deployment"},
    },
    task_soft_time_limit=300,
    task_time_limit=360,
    worker_prefetch_multiplier=1,
)
