"""FastAPI 应用入口（仅骨架：健康检查，无账号业务接口）。"""

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from urllib.parse import urlsplit, urlunsplit

from fastapi import FastAPI

from app.api.health import router as health_router
from app.config import get_settings

logger = logging.getLogger(__name__)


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
        settings.app_name,
        settings.app_version,
        settings.app_env,
        _safe_dsn(settings.database_url),
    )
    yield
    logger.info("service stopped name=%s", settings.app_name)


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(
        level=settings.log_level.upper(),
        format="%(asctime)s %(levelname)-7s [%(name)s] %(message)s",
    )

    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        lifespan=lifespan,
    )
    app.include_router(health_router)
    return app


app = create_app()
