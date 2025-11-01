from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat, config, github, github_oauth, health, sessions, ws
from app.core.config import settings
from app.core.logging import configure_logging
from app.events.lifespan import lifespan


def create_app() -> FastAPI:
    configure_logging()

    app = FastAPI(
        title="Cloud AI Dev Assistant API",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api")
    app.include_router(config.router, prefix="/api")
    app.include_router(sessions.router, prefix="/api")
    app.include_router(chat.router, prefix="/api")
    app.include_router(github.router, prefix="/api")
    app.include_router(github_oauth.router, prefix="/api")
    app.include_router(ws.router)

    return app


app = create_app()
