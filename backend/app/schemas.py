"""接口响应模型（骨架阶段仅健康检查与其统一错误体）。"""

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field


def utc_now_rfc3339() -> str:
    """RFC 3339 UTC 时间串，固定 Z 结尾、毫秒精度。"""
    return (
        datetime.now(timezone.utc)
        .isoformat(timespec="milliseconds")
        .replace("+00:00", "Z")
    )


class CheckResult(BaseModel):
    ok: bool = Field(description="检查是否通过")
    latency_ms: float | None = Field(default=None, description="检查耗时，单位毫秒")
    message: str | None = Field(
        default=None, description="失败原因；不包含连接串、密钥与堆栈"
    )


class HealthResponse(BaseModel):
    status: Literal["ok", "degraded"]
    version: str
    time: str = Field(description="RFC 3339 UTC")
    uptime_seconds: float
    # 可选字段：前端不得依赖
    env: str | None = None


class ReadinessResponse(BaseModel):
    status: Literal["ready", "not_ready"]
    version: str
    time: str = Field(description="RFC 3339 UTC")
    uptime_seconds: float
    # 可选字段：前端不得依赖
    env: str | None = None
    checks: dict[str, CheckResult] = Field(
        description="固定四个键：database / redis / storage / llm_config"
    )


class ErrorDetail(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    """统一错误体：非健康检查的成功路径以外的失败，均用此结构。"""

    error: ErrorDetail
    time: str = Field(description="RFC 3339 UTC")
