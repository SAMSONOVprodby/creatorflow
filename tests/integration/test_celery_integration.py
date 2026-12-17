import os
from uuid import uuid4

import pytest
from celery.result import AsyncResult

from creatorflow.core.config import Settings
from creatorflow.workers.celery_app import create_celery_app

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_CELERY_INTEGRATION") != "1",
    reason="Set RUN_CELERY_INTEGRATION=1 to run against isolated Redis and worker",
)


@pytest.fixture(scope="module")
def app():
    settings = Settings(
        _env_file=None,
        redis_host="127.0.0.1",
        redis_port=56379,
        redis_broker_db=0,
        redis_result_db=1,
        redis_password="",
    )
    with create_celery_app(settings) as instance:
        assert not instance.conf.task_always_eager
        yield instance


@pytest.fixture
def submit(app):
    results = []

    def send(name, **kwargs):
        result = app.send_task(f"creatorflow.system.{name}", kwargs=kwargs)
        results.append(result)
        return result

    yield send
    for result in results:
        if result.ready():
            result.forget()


def test_ping(submit):
    message = str(uuid4())
    result = submit("ping", message=message)
    assert result.get(timeout=20) == {"status": "ok", "message": message}
    assert result.successful()


def test_result_by_id(app, submit):
    result = submit("ping")
    assert result.get(timeout=20) == {"status": "ok", "message": "ping"}
    restored = AsyncResult(result.id, app=app)
    assert restored.get(timeout=5) == {"status": "ok", "message": "ping"}
    assert restored.successful()


def test_unicode(submit):
    message = "Привет, 世界 🌍"
    result = submit("ping", message=message)
    assert result.get(timeout=20) == {"status": "ok", "message": message}


def test_retry(submit):
    result = submit("retry_probe", failures_before_success=2)
    assert result.get(timeout=30) == {"status": "ok", "retries": 2, "attempts": 3}
    assert result.successful()


def test_retry_exhausted(submit):
    result = submit("retry_probe", failures_before_success=5)
    assert isinstance(result.get(timeout=40, propagate=False), ConnectionError)
    assert result.failed()


def test_permanent_error(submit):
    result = submit("retry_probe", permanent_failure=True)
    assert isinstance(result.get(timeout=20, propagate=False), ValueError)
    assert result.failed()


def test_multiple_tasks(submit):
    messages = [str(uuid4()) for _ in range(5)]
    results = [submit("ping", message=message) for message in messages]
    assert len({result.id for result in results}) == len(messages)
    for result, message in zip(results, messages, strict=True):
        assert result.get(timeout=20) == {"status": "ok", "message": message}
