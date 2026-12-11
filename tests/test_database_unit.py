import asyncio
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession

from creatorflow.api.dependencies import DBSession
from creatorflow.core.config import Settings
from creatorflow.db import health
from creatorflow.db.base import Base
from creatorflow.db.session import create_engine, create_session_factory
from creatorflow.main import create_app


def settings(**kwargs):
    return Settings(_env_file=None, environment="testing", **kwargs)


def test_database_url():
    url = settings(
        db_host="localhost",
        db_port=5433,
        db_user="test",
        db_name="test_db",
        db_password=SecretStr("p@:/#word"),
    ).database_url
    assert url.drivername == "postgresql+asyncpg"
    assert (url.host, url.port, url.username, url.database) == (
        "localhost",
        5433,
        "test",
        "test_db",
    )
    assert url.password == "p@:/#word"
    assert "p@:/#word" not in str(url)


@pytest.mark.parametrize("port", [0, -1, 65536])
def test_invalid_port(port):
    with pytest.raises(ValidationError):
        settings(db_port=port)


def test_database_environment(monkeypatch):
    monkeypatch.setenv("DB_ENABLED", "true")
    monkeypatch.setenv("DB_PORT", "5434")
    monkeypatch.setenv("DB_PASSWORD", "test-secret")
    config = settings()
    assert config.db_enabled is True
    assert config.db_port == 5434
    assert config.db_password.get_secret_value() == "test-secret"


def test_engine_empty_password():
    with pytest.raises(ValueError, match="Database password must not be empty"):
        create_engine(settings(db_password=SecretStr("")))


def test_engine_configuration():
    config = settings(db_password=SecretStr("test-secret"))
    with patch("creatorflow.db.session.create_async_engine") as factory:
        assert create_engine(config) is factory.return_value
        factory.assert_called_once_with(
            url=config.database_url,
            pool_size=5,
            max_overflow=10,
            pool_timeout=30,
            pool_pre_ping=True,
            echo=False,
        )


def test_session_factory():
    async def run():
        engine = MagicMock(spec=AsyncEngine)
        factory = create_session_factory(engine)
        async with factory() as first, factory() as second:
            assert isinstance(first, AsyncSession)
            assert first is not second
            assert first.bind is engine
            assert first.sync_session.expire_on_commit is False
            assert first.autoflush is True

    asyncio.run(run())


def test_base_metadata():
    assert Base.metadata is not None


@pytest.fixture
def connection_mock():
    engine = MagicMock(spec=AsyncEngine)
    connection = AsyncMock()
    result = MagicMock()
    result.scalar_one.return_value = 1
    connection.execute.return_value = result
    context = engine.connect.return_value
    context.__aenter__.return_value = connection
    context.__aexit__.return_value = False
    return engine, connection, result, context


@pytest.mark.parametrize("value,expected", [(1, True), (0, False)])
def test_database_check_result(connection_mock, value, expected):
    engine, connection, result, context = connection_mock
    result.scalar_one.return_value = value
    assert asyncio.run(health.check_database_connection(engine)) is expected
    assert str(connection.execute.call_args.args[0]) == "SELECT 1"
    connection.execute.assert_awaited_once()
    context.__aexit__.assert_awaited_once()


@pytest.mark.parametrize("error", [SQLAlchemyError, OSError, TimeoutError])
def test_database_check_connection_error(connection_mock, error):
    engine, _, _, context = connection_mock
    context.__aenter__.side_effect = error("unavailable")
    assert asyncio.run(health.check_database_connection(engine)) is False


def test_database_check_query_error(connection_mock):
    engine, connection, _, context = connection_mock
    connection.execute.side_effect = SQLAlchemyError("query failed")
    assert asyncio.run(health.check_database_connection(engine)) is False
    context.__aexit__.assert_awaited_once()


@pytest.mark.parametrize("stage", ["connect", "execute"])
def test_database_check_timeout(connection_mock, monkeypatch, stage):
    engine, connection, _, context = connection_mock

    async def slow(*args, **kwargs):
        await asyncio.sleep(10)

    monkeypatch.setattr(health, "DATABASE_CHECK_TIMEOUT", 0.01)
    if stage == "connect":
        context.__aenter__.side_effect = slow
    else:
        connection.execute.side_effect = slow
    assert asyncio.run(health.check_database_connection(engine)) is False
    if stage == "execute":
        context.__aexit__.assert_awaited_once()


def test_database_check_unexpected_error(connection_mock):
    engine, connection, _, _ = connection_mock
    connection.execute.side_effect = RuntimeError("bug")
    with pytest.raises(RuntimeError, match="bug"):
        asyncio.run(health.check_database_connection(engine))


@pytest.mark.parametrize(
    "enabled,has_engine,available,code,database",
    [
        (False, False, False, 200, "disabled"),
        (True, True, True, 200, "ok"),
        (True, True, False, 503, "unavailable"),
        (True, False, False, 503, "unavailable"),
    ],
)
def test_readiness(enabled, has_engine, available, code, database):
    app = create_app(settings(db_enabled=False))
    with TestClient(app) as client:
        app.state.settings.db_enabled = enabled
        engine = MagicMock(spec=AsyncEngine) if has_engine else None
        app.state.engine = engine
        try:
            with patch(
                "creatorflow.api.routes.health.check_database_connection",
                new_callable=AsyncMock,
                return_value=available,
            ) as check:
                response = client.get("/ready")
                assert response.status_code == code
                assert response.json() == {
                    "status": "ready" if code == 200 else "not_ready",
                    "database": database,
                }
                if enabled and has_engine:
                    check.assert_awaited_once_with(engine)
                else:
                    check.assert_not_awaited()
                assert client.get("/health").json() == {"status": "ok"}
        finally:
            app.state.engine = None


def test_readiness_openapi():
    app = create_app(settings(db_enabled=False))
    assert "503" in app.openapi()["paths"]["/ready"]["get"]["responses"]


def test_lifespan_disabled():
    app = create_app(settings(db_enabled=False))
    with patch("creatorflow.main.create_engine") as factory, TestClient(app):
        assert app.state.engine is None
        assert app.state.session_factory is None
        factory.assert_not_called()


def test_lifespan_enabled():
    config = settings(db_enabled=True)
    app = create_app(config)
    engine = MagicMock(spec=AsyncEngine)
    with (
        patch("creatorflow.main.create_engine", return_value=engine) as factory,
        patch("creatorflow.main.create_session_factory") as sessions,
    ):
        with TestClient(app):
            assert app.state.engine is engine
            assert app.state.session_factory is sessions.return_value
            factory.assert_called_once_with(config)
            sessions.assert_called_once_with(engine)
        engine.dispose.assert_awaited_once()


def test_lifespan_startup_failure():
    app = create_app(settings(db_enabled=True, db_password=SecretStr("")))
    with pytest.raises(ValueError, match="Database password must not be empty"):
        with TestClient(app):
            pass


def test_lifespan_factory_failure_disposes_engine():
    app = create_app(settings(db_enabled=True))
    engine = MagicMock(spec=AsyncEngine)
    with (
        patch("creatorflow.main.create_engine", return_value=engine),
        patch(
            "creatorflow.main.create_session_factory",
            side_effect=RuntimeError("failure"),
        ),
        pytest.raises(RuntimeError, match="failure"),
    ):
        with TestClient(app):
            pass
    engine.dispose.assert_awaited_once()


def dependency_app():
    app = FastAPI()

    @app.get("/session")
    async def route(session: DBSession):
        return {"available": session is not None}

    return app


def test_dependency_disabled():
    app = dependency_app()
    app.state.session_factory = None
    with TestClient(app) as client:
        response = client.get("/session")
    assert response.status_code == 503
    assert response.json() == {"detail": "Database is not configured"}


def test_dependency_session_cleanup():
    app = dependency_app()
    factory = MagicMock()
    context = factory.return_value
    context.__aenter__.return_value = MagicMock(spec=AsyncSession)
    app.state.session_factory = factory
    with TestClient(app) as client:
        assert client.get("/session").json() == {"available": True}
    factory.assert_called_once()
    context.__aexit__.assert_awaited_once()
