import pytest
from pydantic import SecretStr, ValidationError

from creatorflow.core.config import Settings


@pytest.fixture(autouse=True)
def clear_redis_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    for name in (
        "REDIS_HOST",
        "REDIS_PORT",
        "REDIS_PASSWORD",
        "REDIS_BROKER_DB",
        "REDIS_RESULT_DB",
    ):
        monkeypatch.delenv(name, raising=False)
        monkeypatch.delenv(name.lower(), raising=False)


def test_redis_defaults() -> None:
    settings = Settings(_env_file=None)
    assert settings.redis_host == "127.0.0.1"
    assert settings.redis_port == 6379
    assert settings.redis_password.get_secret_value() == ""
    assert settings.redis_broker_db == 0
    assert settings.redis_result_db == 1


def test_redis_environment_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("REDIS_HOST", "redis")
    monkeypatch.setenv("REDIS_PORT", "6380")
    monkeypatch.setenv("REDIS_PASSWORD", "test-only-password")
    monkeypatch.setenv("REDIS_BROKER_DB", "2")
    monkeypatch.setenv("REDIS_RESULT_DB", "3")
    settings = Settings(_env_file=None)
    assert settings.redis_host == "redis"
    assert settings.redis_port == 6380
    assert settings.redis_password.get_secret_value() == "test-only-password"
    assert settings.redis_broker_db == 2
    assert settings.redis_result_db == 3


@pytest.mark.parametrize("port", [0, 65536])
def test_invalid_redis_port(port: int) -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None, redis_port=port)
    assert exc.value.errors()[0]["loc"] == ("redis_port",)


@pytest.mark.parametrize("port", [1, 65535])
def test_redis_port_boundaries(port: int) -> None:
    assert Settings(_env_file=None, redis_port=port).redis_port == port


@pytest.mark.parametrize("field", ["redis_broker_db", "redis_result_db"])
@pytest.mark.parametrize("index", [-1, 16])
def test_invalid_redis_database_index(field: str, index: int) -> None:
    with pytest.raises(ValidationError) as exc:
        Settings(_env_file=None, **{field: index})
    assert exc.value.errors()[0]["loc"] == (field,)


@pytest.mark.parametrize("field", ["redis_broker_db", "redis_result_db"])
@pytest.mark.parametrize("index", [0, 15])
def test_redis_database_index_boundaries(field: str, index: int) -> None:
    settings = Settings(_env_file=None, **{field: index})
    assert getattr(settings, field) == index


def test_redis_password_is_secret() -> None:
    password = "test-only-secret"
    settings = Settings(_env_file=None, redis_password=SecretStr(password))
    assert isinstance(settings.redis_password, SecretStr)
    assert settings.redis_password.get_secret_value() == password
    assert password not in repr(settings)
    assert password not in settings.model_dump_json()
