"""FastAPI 应用入口（仅骨架：健康检查，无账号业务接口）。"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlsplit, urlunsplit

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.api.health import router as health_router
from app.config import get_settings
from app.logging_setup import setup_logging
from app.state import state

logger = logging.getLogger(__name__)

# 服务标识沿用 Compose 的 service 名，不再有 APP_NAME 变量
SERVICE_NAME = "backend"


def _safe_dsn(dsn: str) -> str:
    """去掉密码，仅用于日志展示。"""
    parts = urlsplit(dsn)
    if parts.password is None:
        return dsn
    netloc = f"{parts.username}:***@{parts.hostname}"
    if parts.port:
        netloc += f":{parts.port}"
    return urlunsplit(parts._replace(netloc=netloc))


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    logger.info(
        "service started name=%s version=%s env=%s db=%s",
        SERVICE_NAME,
        settings.app_version,
        settings.app_env,
        _safe_dsn(settings.database_url),
    )
    yield
    # 关停期间 /health 返回 503 + 统一错误体
    state.shutting_down = True
    logger.info("service stopping name=%s", SERVICE_NAME)


def create_app() -> FastAPI:
    settings = get_settings()
    setup_logging(settings)

    docs_enabled = settings.enable_api_docs
    app = FastAPI(
        title=SERVICE_NAME,
        version=settings.app_version,
        lifespan=lifespan,
        docs_url="/docs" if docs_enabled else None,
        redoc_url="/redoc" if docs_enabled else None,
        openapi_url="/openapi.json" if docs_enabled else None,
    )

    if origins := settings.cors_origins_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=origins,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )
    if hosts := settings.trusted_hosts_list:
        app.add_middleware(TrustedHostMiddleware, allowed_hosts=hosts)

    app.include_router(health_router)
    return app


app = create_app()
