from creatorflow.workers.celery_app import celery_app
from creatorflow.workers.tasks.system import ping


def test_ping_default_message():
    assert ping() == {"status": "ok", "message": "ping"}


def test_ping_custom_message():
    assert ping("hello") == {"status": "ok", "message": "hello"}


def test_ping_empty_message():
    assert ping("") == {"status": "ok", "message": ""}


def test_ping_unicode_message():
    assert ping("Привет 🌍") == {"status": "ok", "message": "Привет 🌍"}


def test_ping_task_name():
    assert ping.name == "creatorflow.system.ping"


def test_ping_task_registration():
    registered = celery_app.tasks["creatorflow.system.ping"]
    assert registered.run is ping.run


def test_ping_local_apply(monkeypatch):
    monkeypatch.setitem(celery_app.conf, "task_store_eager_result", False)
    result = ping.apply(kwargs={"message": "local"}, throw=True)
    assert result.successful()
    assert result.get() == {"status": "ok", "message": "local"}


def test_task_module_inclusion():
    assert "creatorflow.workers.tasks.system" in celery_app.conf.include
