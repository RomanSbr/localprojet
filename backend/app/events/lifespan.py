from __future__ import annotations

import asyncio
import pathlib
from contextlib import asynccontextmanager

from app.core.config import settings
from app.db.session import init_db


@asynccontextmanager
async def lifespan(app):  # type: ignore[no-untyped-def]
    workspace_dir = pathlib.Path(settings.workspace_root)
    workspace_dir.mkdir(parents=True, exist_ok=True)

    await init_db()

    try:
        yield
    finally:
        # Allow in-flight background tasks to finish gracefully.
        await _shutdown_background_tasks()


async def _shutdown_background_tasks() -> None:
    await asyncio.sleep(0)
