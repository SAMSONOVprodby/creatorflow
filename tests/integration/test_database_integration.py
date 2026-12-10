import asyncio
import os
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import text

from creatorflow.core.config import Settings
from creatorflow.db.health import check_database_connection
from creatorflow.db.session import create_engine, create_session_factory
from creatorflow.main import create_app

pytestmark = pytest.mark.skipif(
    os.getenv("RUN_DB_INTEGRATION") != "1",
    reason="Set RUN_DB_INTEGRATION=1 to run against compose.test.yaml",
)


@pytest.fixture
def db_settings():
    return Settings(
        _env_file=None,
        environment="testing",
        db_enabled=True,
        db_host="127.0.0.1",
        db_port=55432,
        db_user="creatorflow_test",
        db_password=SecretStr("local_test_only"),
        db_name="creatorflow_test",
    )


def test_real_connection(db_settings):
    async def run():
        engine = create_engine(db_settings)
        try:
            assert await check_database_connection(engine)
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT current_database()"))
                assert result.scalar_one() == "creatorflow_test"
        finally:
            await engine.dispose()

    asyncio.run(run())


@pytest.mark.parametrize(
    "mode", ["commit", "rollback", "exception", "close", "isolation"]
)
def test_transactions(db_settings, mode):
    async def run():
        engine = create_engine(db_settings)
        factory = create_session_factory(engine)
        table = f"test_tx_{uuid4().hex}"
        try:
            async with engine.begin() as connection:
                await connection.execute(
                    text(f"CREATE TABLE {table} (id INTEGER PRIMARY KEY)")
                )
            insert = text(f"INSERT INTO {table} (id) VALUES (1)")
            count = text(f"SELECT count(*) FROM {table}")
            async with factory() as session:
                if mode == "exception":
                    with pytest.raises(RuntimeError, match="abort"):
                        async with session.begin():
                            await session.execute(insert)
                            raise RuntimeError("abort")
                else:
                    await session.execute(insert)
                    if mode == "commit":
                        await session.commit()
                    elif mode == "rollback":
                        await session.rollback()
                    elif mode == "isolation":
                        async with factory() as observer:
                            assert (await observer.execute(count)).scalar_one() == 0
                        await session.commit()
            async with factory() as observer:
                expected = 1 if mode in {"commit", "isolation"} else 0
                assert (await observer.execute(count)).scalar_one() == expected
        finally:
            try:
                async with engine.begin() as connection:
                    await connection.execute(text(f"DROP TABLE IF EXISTS {table}"))
            finally:
                await engine.dispose()

    asyncio.run(run())


def test_real_readiness(db_settings):
    with TestClient(create_app(db_settings)) as client:
        response = client.get("/ready")
        assert response.status_code == 200
        assert response.json() == {"status": "ready", "database": "ok"}
