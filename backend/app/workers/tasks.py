"""Celery background tasks for ModelOps."""

from app.workers.celery_app import celery_app


@celery_app.task(name="modelops.health_ping")
def health_ping() -> str:
    return "pong"
