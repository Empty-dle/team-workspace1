"""健康检查接口。

契约来源：api/openapi.yaml 在本仓库中不存在，以下为按最小定义实现的响应体，
待架构设计师补齐契约文件后对齐（字段名、状态码以契约文件为准）。
"""

import logging

from fastapi import APIRouter, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.exc import SQLAlchemyError

from app.config import get_settings
from app.db import check_database

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


class HealthResponse(BaseModel):
    status: str = Field(description="ok：进程存活")
    service: str
    version: str
    env: str


class CheckResult(BaseModel):
    status: str = Field(description="ok / error")
    latency_ms: float | None = None
    error: str | None = None


class ReadinessResponse(BaseModel):
    status: str = Field(description="ready / not_ready")
    service: str
    version: str
    env: str
    checks: dict[str, CheckResult]


@router.get("", response_model=HealthResponse, summary="存活检查")
def health() -> HealthResponse:
    """只反映进程存活，不访问外部依赖，供容器/进程存活探针使用。"""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        version=settings.app_version,
        env=settings.app_env,
    )


@router.get("/ready", response_model=ReadinessResponse, summary="就绪检查")
def readiness(response: Response) -> ReadinessResponse:
    """检查数据库连通性；不可用时返回 503，供流量接入判断。"""
    settings = get_settings()
    try:
        latency_ms = check_database()
        checks = {"database": CheckResult(status="ok", latency_ms=latency_ms)}
        overall = "ready"
    except SQLAlchemyError as exc:
        logger.warning("readiness check failed: database unreachable: %s", exc)
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        checks = {
            "database": CheckResult(
                status="error",
                error=f"{type(exc).__name__}: {exc.orig if exc.orig is not None else exc}",
            )
        }
        overall = "not_ready"

    return ReadinessResponse(
        status=overall,
        service=settings.app_name,
        version=settings.app_version,
        env=settings.app_env,
        checks=checks,
    )
