from celery import Celery
from app.config import CELERY_BROKER_URL, CELERY_RESULT_BACKEND, ENV
import os

# For Docker, use redis service name; for local dev use localhost
redis_url = CELERY_BROKER_URL
if ENV != "production" and os.getenv("DOCKER_ENV") != "true":
    redis_url = "redis://localhost:6379/0"

celery_app = Celery(
    "data_processing",
    broker=redis_url,
    backend=redis_url
)

# Configure Celery
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    task_track_started=True,
    task_acks_late=True,
    worker_prefetch_multiplier=1,
    task_retry_kwargs={
        "max_retries": 3,
        "countdown": 1,
    },
)
