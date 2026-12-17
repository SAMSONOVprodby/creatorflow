import pytest
from pydantic import ValidationError

from creatorflow.core.config import Settings
from creatorflow.workers.celery_app import create_celery_app


@pytest.fixture(autouse=True)
def clear_celery_environment(monkeypatch):
    for name in (
        "CELERY_TASK_SOFT_TIME_LIMIT",
        "CELERY_TASK_TIME_LIMIT",
        "CELERY_WORKER_PREFETCH_MULTIPLIER",
        "CELERY_TASK_ACKS_LATE",
        "CELERY_TASK_REJECT_ON_WORKER_LOST",
    ):
        monkeypatch.delenv(name, raising=False)


def test_reliability_defaults():
    settings = Settings(_env_file=None)
    assert settings.celery_task_soft_time_limit == 240
    assert settings.celery_task_time_limit == 300
    assert settings.celery_worker_prefetch_multiplier == 1
    assert settings.celery_task_acks_late is False
    assert settings.celery_task_reject_on_worker_lost is False


def test_reliability_environment_override(monkeypatch):
    monkeypatch.setenv("CELERY_TASK_SOFT_TIME_LIMIT", "60")
    monkeypatch.setenv("CELERY_TASK_TIME_LIMIT", "120")
    monkeypatch.setenv("CELERY_WORKER_PREFETCH_MULTIPLIER", "2")
    monkeypatch.setenv("CELERY_TASK_ACKS_LATE", "true")
    monkeypatch.setenv("CELERY_TASK_REJECT_ON_WORKER_LOST", "true")
    settings = Settings(_env_file=None)
    assert settings.celery_task_soft_time_limit == 60
    assert settings.celery_task_time_limit == 120
    assert settings.celery_worker_prefetch_multiplier == 2
    assert settings.celery_task_acks_late is True
    assert settings.celery_task_reject_on_worker_lost is True


@pytest.mark.parametrize(
    "field",
    [
        "celery_task_soft_time_limit",
        "celery_task_time_limit",
        "celery_worker_prefetch_multiplier",
    ],
)
@pytest.mark.parametrize("value", [0, -1])
def test_invalid_positive_settings(field, value):
    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None, **{field: value})
    assert any(error["loc"] == (field,) for error in exc_info.value.errors())


@pytest.mark.parametrize("soft,hard", [(300, 240), (300, 300)])
def test_invalid_time_limit_relationship(soft, hard):
    with pytest.raises(ValidationError) as exc_info:
        Settings(
            _env_file=None,
            celery_task_soft_time_limit=soft,
            celery_task_time_limit=hard,
        )
    assert any(error["loc"] == () for error in exc_info.value.errors())


def test_minimum_valid_limits():
    settings = Settings(
        _env_file=None,
        celery_task_soft_time_limit=1,
        celery_task_time_limit=2,
        celery_worker_prefetch_multiplier=1,
    )
    assert settings.celery_task_soft_time_limit == 1
    assert settings.celery_task_time_limit == 2
    assert settings.celery_worker_prefetch_multiplier == 1


@pytest.mark.parametrize(
    "soft,hard,prefetch,late_ack,reject",
    [(240, 300, 1, False, False), (60, 120, 2, True, True)],
)
def test_application_reliability_configuration(soft, hard, prefetch, late_ack, reject):
    settings = Settings(
        _env_file=None,
        celery_task_soft_time_limit=soft,
        celery_task_time_limit=hard,
        celery_worker_prefetch_multiplier=prefetch,
        celery_task_acks_late=late_ack,
        celery_task_reject_on_worker_lost=reject,
    )
    with create_celery_app(settings) as app:
        assert app.conf.task_soft_time_limit == soft
        assert app.conf.task_time_limit == hard
        assert app.conf.worker_prefetch_multiplier == prefetch
        assert app.conf.task_acks_late is late_ack
        assert app.conf.task_reject_on_worker_lost is reject
