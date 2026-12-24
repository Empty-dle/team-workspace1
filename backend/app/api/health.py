"""健康检查接口。

口径（架构设计师 2026-12-24 确认）：
- GET /health：status(ok|degraded) / version / time / uptime_seconds；不查数据库；
  进程关停时返回 503 + 统一错误体。
- GET /health/ready：就绪 200 status=ready；未就绪 503 且响应体结构与 200 完全一致，
  仅 status=not_ready、失败项 ok=false 并带 message。
- checks 固定四个键：database / redis / storage / llm_config。
"""

import logging

from fastapi import APIRouter, Response, status
from fastapi.responses import JSONResponse

from app.config import get_settings
from app.health_checks import run_readiness_checks
from app.schemas import (
    ErrorDetail,
    ErrorResponse,
    HealthResponse,
    ReadinessResponse,
    utc_now_rfc3339,
)
from app.state import state

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/health", tags=["health"])


@router.get(
    "",
    response_model=HealthResponse,
    responses={503: {"model": ErrorResponse, "description": "进程正在关停"}},
    summary="存活检查",
)
def health() -> HealthResponse | JSONResponse:
    """只反映进程存活，不访问数据库/缓存等外部依赖。"""
    if state.shutting_down:
        body = ErrorResponse(
            error=ErrorDetail(
                code="SERVICE_SHUTTING_DOWN", message="service is shutting down"
            ),
            time=utc_now_rfc3339(),
        )
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, content=body.model_dump()
        )

    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=settings.app_version,
        time=utc_now_rfc3339(),
        uptime_seconds=state.uptime_seconds,
        env=settings.app_env,
    )


@router.get(
    "/ready",
    response_model=ReadinessResponse,
    responses={503: {"model": ReadinessResponse, "description": "未就绪，响应体结构同 200"}},
    summary="就绪检查",
)
def readiness(response: Response) -> ReadinessResponse:
    settings = get_settings()
    checks = run_readiness_checks()
    ready = all(item.ok for item in checks.values())

    if not ready:
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
        failed = [name for name, item in checks.items() if not item.ok]
        logger.warning("readiness not ready, failed checks: %s", ", ".join(failed))

    return ReadinessResponse(
        status="ready" if ready else "not_ready",
        version=settings.app_version,
        time=utc_now_rfc3339(),
        uptime_seconds=state.uptime_seconds,
        env=settings.app_env,
        checks=checks,
    )
