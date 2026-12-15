from creatorflow.workers.celery_app import celery_app


@celery_app.task(name="creatorflow.system.ping")
def ping(message: str = "ping") -> dict[str, str]:
    return {"status": "ok", "message": message}
