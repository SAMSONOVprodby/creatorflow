import pytest

from creatorflow.workers.celery_app import celery_app
from creatorflow.workers.tasks.system import retry_probe


@pytest.fixture(autouse=True)
def disable_eager_result_storage(monkeypatch):
    monkeypatch.setitem(celery_app.conf, "task_store_eager_result", False)


def test_retry_probe_registration():
    assert retry_probe.name == "creatorflow.system.retry_probe"
    assert celery_app.tasks[retry_probe.name].run == retry_probe.run


def test_retry_probe_policy():
    assert retry_probe.max_retries == 3
    assert retry_probe.autoretry_for == (ConnectionError,)
    assert retry_probe.retry_backoff == 2
    assert retry_probe.retry_backoff_max == 60
    assert retry_probe.retry_jitter is True


@pytest.mark.parametrize("failures", [0, 1, 2, 3])
def test_retry_probe_success(failures):
    result = retry_probe.apply(
        kwargs={"failures_before_success": failures}, throw=False
    )
    assert result.successful()
    assert result.get() == {
        "status": "ok",
        "retries": failures,
        "attempts": failures + 1,
    }


def test_retry_probe_exhausted():
    result = retry_probe.apply(kwargs={"failures_before_success": 5}, throw=False)
    assert result.failed()
    assert isinstance(result.get(propagate=False), ConnectionError)


@pytest.mark.parametrize(
    "kwargs",
    [{"permanent_failure": True}, {"failures_before_success": -1}],
)
def test_retry_probe_permanent_error(kwargs, monkeypatch):
    def unexpected_retry(*args, **kwargs):
        pytest.fail("Permanent errors must not trigger retry")

    monkeypatch.setattr(retry_probe, "retry", unexpected_retry)
    result = retry_probe.apply(kwargs=kwargs, throw=False)
    assert result.failed()
    assert isinstance(result.get(propagate=False), ValueError)
