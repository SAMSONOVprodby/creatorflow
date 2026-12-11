import asyncio

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

DATABASE_CHECK_TIMEOUT = 3.0


async def check_database_connection(
    engine: AsyncEngine,
) -> bool:
    try:
        async with asyncio.timeout(DATABASE_CHECK_TIMEOUT):
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT 1"))
                return bool(result.scalar_one() == 1)
    except (SQLAlchemyError, OSError, TimeoutError):
        return False
