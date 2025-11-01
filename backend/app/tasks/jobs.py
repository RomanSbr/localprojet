from __future__ import annotations

import subprocess
from typing import Sequence

from structlog import get_logger


logger = get_logger(__name__)


def run_command(command: Sequence[str], cwd: str | None = None) -> dict[str, object]:
    """Execute a shell command and capture output."""
    logger.info("jobs.run_command.start", command=command, cwd=cwd)
    completed = subprocess.run(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        text=True,
    )
    logger.info(
        "jobs.run_command.finish",
        command=command,
        returncode=completed.returncode,
    )
    return {
        "stdout": completed.stdout,
        "stderr": completed.stderr,
        "returncode": completed.returncode,
    }
