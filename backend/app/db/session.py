from __future__ import annotations

import asyncio
import pathlib
from collections.abc import AsyncIterator

from alembic import command
from alembic.config import Config as AlembicConfig
from sqlalchemy import inspect
from sqlalchemy.exc import OperationalError
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.config import settings

BASE_DIR = pathlib.Path(__file__).resolve().parents[2]
ALEMBIC_INI_PATH = BASE_DIR / "alembic.ini"
ALEMBIC_SCRIPT_LOCATION = BASE_DIR / "alembic"

engine = create_async_engine(
    settings.database_url,
    echo=settings.environment == "development",
    future=True,
)

SessionLocal = async_sessionmaker(
    engine,
    expire_on_commit=False,
    class_=AsyncSession,
)


async def init_db() -> None:
    if not ALEMBIC_INI_PATH.exists():
        raise RuntimeError(f"Alembic configuration not found at {ALEMBIC_INI_PATH}")

    alembic_cfg = AlembicConfig(str(ALEMBIC_INI_PATH))
    alembic_cfg.set_main_option("script_location", str(ALEMBIC_SCRIPT_LOCATION))
    alembic_cfg.set_main_option("sqlalchemy.url", settings.database_url)

    has_version_table = False
    has_chat_sessions = False

    max_attempts = 10
    delay_seconds = 1.0

    for attempt in range(1, max_attempts + 1):
        try:
            async with engine.begin() as conn:
                def _inspect_schema(sync_conn):
                    inspector = inspect(sync_conn)
                    return inspector.has_table("alembic_version"), inspector.has_table("chat_sessions")

                has_version_table, has_chat_sessions = await conn.run_sync(_inspect_schema)
            break
        except (OSError, OperationalError) as exc:
            if attempt == max_attempts:
                raise RuntimeError("Database is unavailable; cannot run migrations") from exc
            await asyncio.sleep(delay_seconds)
            delay_seconds = min(delay_seconds * 2, 10.0)

    if not has_version_table:
        stamp_revision = "0001" if has_chat_sessions else "base"
        await asyncio.to_thread(command.stamp, alembic_cfg, stamp_revision)

    await asyncio.to_thread(command.upgrade, alembic_cfg, "head")


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
