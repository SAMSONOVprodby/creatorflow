import pytest
from pydantic import SecretStr

from creatorflow.core.config import Settings


@pytest.mark.parametrize(
    "attribute, database", [("redis_broker_url", 0), ("redis_result_backend_url", 1)]
)
@pytest.mark.parametrize(
    "password, auth",
    [
        ("", ""),
        ("test-password", ":test-password@"),
        ("test@123:/#% +", ":test%40123%3A%2F%23%25%20%2B@"),
    ],
)
def test_redis_url(attribute, database, password, auth):
    settings = Settings(
        _env_file=None,
        redis_host="127.0.0.1",
        redis_port=6379,
        redis_password=SecretStr(password),
        redis_broker_db=0,
        redis_result_db=1,
    )
    assert getattr(settings, attribute) == f"redis://{auth}127.0.0.1:6379/{database}"


@pytest.mark.parametrize(
    "attribute, database", [("redis_broker_url", 3), ("redis_result_backend_url", 7)]
)
def test_custom_redis_url(attribute, database):
    settings = Settings(
        _env_file=None,
        redis_host="redis",
        redis_port=6380,
        redis_password=SecretStr(""),
        redis_broker_db=3,
        redis_result_db=7,
    )
    assert getattr(settings, attribute) == f"redis://redis:6380/{database}"
