from __future__ import annotations

import asyncio
import json
from typing import Sequence
from uuid import UUID

from structlog import get_logger

from app.db.session import SessionLocal
from app.models.db import JobStatus
from app.services.events import event_bus
from app.services.workspace import WorkspaceService
from app.tasks.jobs import run_command

logger = get_logger(__name__)


class JobRunnerService:
    async def dispatch_job(
        self,
        *,
        session_id: UUID,
        command: Sequence[str],
        cwd: str | None = None,
        tool_call_id: UUID | None = None,
        workspace: WorkspaceService,
    ) -> UUID:
        command_list = [str(part) for part in command]
        command_str = json.dumps(command_list)
        job = await workspace.record_job(
            session_id,
            command=command_str,
            cwd=cwd,
            tool_call_id=tool_call_id,
        )

        asyncio.create_task(
            self._execute_job(job.id, command_list, cwd=cwd),
            name=f"job-runner-{job.id}",
        )
        await event_bus.broadcast(
            session_id,
            {
                "type": "job",
                "payload": {
                    "id": str(job.id),
                    "status": job.status.value,
                    "command": command_list,
                    "created_at": job.created_at.isoformat(),
                },
            },
        )
        return job.id

    async def _execute_job(self, job_id: UUID, command: list[str], cwd: str | None = None) -> None:
        async with SessionLocal() as session:
            workspace = WorkspaceService(session)
            job = await workspace.update_job_status(job_id, JobStatus.RUNNING)
            await event_bus.broadcast(
                job.session_id,
                {
                    "type": "job",
                    "payload": {
                        "id": str(job.id),
                        "status": JobStatus.RUNNING.value,
                        "command": command,
                        "started_at": job.started_at.isoformat() if job.started_at else None,
                    },
                },
            )

        result = await asyncio.to_thread(run_command, command, cwd)
        exit_code = int(result["returncode"])
        status = JobStatus.SUCCEEDED if exit_code == 0 else JobStatus.FAILED

        async with SessionLocal() as session:
            workspace = WorkspaceService(session)
            job = await workspace.update_job_status(
                job_id,
                status,
                exit_code=exit_code,
                stdout=result["stdout"],
                stderr=result["stderr"],
            )
            await event_bus.broadcast(
                job.session_id,
                {
                    "type": "job",
                    "payload": {
                        "id": str(job.id),
                        "status": job.status.value,
                        "exit_code": job.exit_code,
                        "stdout": job.stdout,
                        "stderr": job.stderr,
                        "finished_at": job.finished_at.isoformat() if job.finished_at else None,
                    },
                },
            )


job_runner = JobRunnerService()
