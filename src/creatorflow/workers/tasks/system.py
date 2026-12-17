from typing import Any

from celery import Task

from creatorflow.workers.celery_app import celery_app


@celery_app.task(name="creatorflow.system.ping")
def ping(message: str = "ping") -> dict[str, str]:
    return {"status": "ok", "message": message}


@celery_app.task(
    name="creatorflow.system.retry_probe",
    bind=True,
    autoretry_for=(ConnectionError,),
    max_retries=3,
    retry_backoff=2,
    retry_backoff_max=60,
    retry_jitter=True,
)
def retry_probe(
    self: Task[Any, Any],
    failures_before_success: int = 0,
    permanent_failure: bool = False,
) -> dict[str, str | int]:
    if failures_before_success < 0:
        raise ValueError("failures_before_success must be non-negative")
    if permanent_failure:
        raise ValueError("Simulated permanent failure")
    if self.request.retries < failures_before_success:
        raise ConnectionError("Simulated transient failure")
    return {
        "status": "ok",
        "retries": self.request.retries,
        "attempts": self.request.retries + 1,
    }
