import pytest
from celery import Celery
from pydantic import SecretStr

from creatorflow.core.config import Settings
from creatorflow.workers.celery_app import create_celery_app


@pytest.fixture
def settings():
    return Settings(
        _env_file=None,
        redis_host="redis-test",
        redis_port=6380,
        redis_password=SecretStr(""),
        redis_broker_db=3,
        redis_result_db=7,
    )


@pytest.fixture
def app(settings, monkeypatch):
    monkeypatch.delenv("CELERY_BROKER_URL", raising=False)
    monkeypatch.delenv("CELERY_RESULT_BACKEND", raising=False)
    with create_celery_app(settings) as instance:
        yield instance


def test_application(app):
    assert isinstance(app, Celery)
    assert app.main == "creatorflow"


def test_custom_settings(app):
    assert app.conf.broker_url == "redis://redis-test:6380/3"
    assert app.conf.result_backend == "redis://redis-test:6380/7"


def test_serialization(app):
    assert app.conf.task_serializer == "json"
    assert app.conf.result_serializer == "json"
    assert app.conf.accept_content == ["json"]


def test_time_configuration(app):
    assert app.conf.timezone == "UTC"
    assert app.conf.enable_utc is True


def test_result_configuration(app):
    assert app.conf.task_track_started is True
    assert app.conf.task_ignore_result is False
    assert app.conf.result_expires == 3600


def test_broker_configuration(app):
    assert app.conf.broker_connection_retry_on_startup is True
    assert app.conf.task_always_eager is False


def test_independent_applications(app, settings):
    with create_celery_app(settings) as other:
        assert other is not app
        other.conf.result_expires = 120
        assert app.conf.result_expires == 3600
