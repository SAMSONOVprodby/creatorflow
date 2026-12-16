from celery import Celery

from creatorflow.core.config import Settings


def create_celery_app(settings: Settings | None = None) -> Celery:
    if settings is None:
        settings = Settings()

    app = Celery(
        "creatorflow",
        broker=settings.redis_broker_url,
        backend=settings.redis_result_backend_url,
        include=["creatorflow.workers.tasks.system"],
    )

    app.conf.update(
        task_serializer="json",
        result_serializer="json",
        accept_content=["json"],
        timezone="UTC",
        enable_utc=True,
        task_track_started=True,
        task_ignore_result=False,
        result_expires=3600,
        broker_connection_retry_on_startup=True,
        task_always_eager=False,
        task_soft_time_limit=settings.celery_task_soft_time_limit,
        task_time_limit=settings.celery_task_time_limit,
        worker_prefetch_multiplier=settings.celery_worker_prefetch_multiplier,
        task_acks_late=settings.celery_task_acks_late,
        task_reject_on_worker_lost=settings.celery_task_reject_on_worker_lost,
    )

    return app


celery_app: Celery = create_celery_app()
