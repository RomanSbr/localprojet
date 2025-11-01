from __future__ import annotations

import pathlib
from functools import lru_cache
from typing import Any

from pydantic import HttpUrl, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = pathlib.Path(__file__).resolve().parent.parent.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        arbitrary_types_allowed=True
    )

    environment: str = "development"
    log_level: str = "INFO"

    timeweb_agent_access_id: str
    timeweb_agent_base_url: HttpUrl = (
        "https://agent.timeweb.cloud/api/v1/cloud-ai/agents/c05ecd9e-ac52-43b8-b85f-966e49da4ebc/v1"
    )
    timeweb_agent_token: SecretStr | None = None

    github_pat: SecretStr | None = None
    github_default_owner: str | None = None
    github_client_id: str | None = None
    github_client_secret: SecretStr | None = None
    github_oauth_callback_url: HttpUrl | None = None
    github_state_secret: SecretStr = SecretStr("change-me")

    workspace_root: pathlib.Path = BASE_DIR / "app_data" / "workspaces"
    workspace_default_branch_prefix: str = "ai-assistant"

    database_url: str = "postgresql+asyncpg://assistant:assistant@postgres:5432/assistant"
    redis_url: str = "redis://redis:6379/0"

    cors_allow_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]
    access_token_expire_minutes: int = 60 * 12
    jwt_secret_key: SecretStr = SecretStr("change-me")
    jwt_algorithm: str = "HS256"

    def dict_for_frontend(self) -> dict[str, Any]:
        return {
            "environment": self.environment,
            "timeweb": {
                "agent_access_id": self.timeweb_agent_access_id,
                "base_url": str(self.timeweb_agent_base_url),
            },
            "github": {
                "client_id": self.github_client_id,
                "callback_url": str(self.github_oauth_callback_url) if self.github_oauth_callback_url else None,
            },
        }


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]


settings = get_settings()
