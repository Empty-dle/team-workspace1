"""就绪检查的四个固定检查项：database / redis / storage / llm_config。

约定：
- 每项返回 ok / latency_ms / message；
- message 只给结论与异常类名，绝不带连接串、密钥、堆栈；
- llm_config 只校验环境变量是否齐全，不发起真实模型调用。
"""

import tempfile
import time
from pathlib import Path

import redis
from sqlalchemy import text

from app.config import get_settings
from app.db import engine
from app.schemas import CheckResult

CHECK_TIMEOUT_SECONDS = 1.0


def _elapsed_ms(started: float) -> float:
    return round((time.perf_counter() - started) * 1000, 2)


def check_database() -> CheckResult:
    started = time.perf_counter()
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # 驱动异常类型多样，统一收敛为结论
        return CheckResult(ok=False, message=f"database unavailable ({type(exc).__name__})")
    return CheckResult(ok=True, latency_ms=_elapsed_ms(started))


def check_redis() -> CheckResult:
    settings = get_settings()
    started = time.perf_counter()
    client = None
    try:
        client = redis.Redis.from_url(
            settings.redis_url,
            socket_connect_timeout=CHECK_TIMEOUT_SECONDS,
            socket_timeout=CHECK_TIMEOUT_SECONDS,
        )
        client.ping()
    except Exception as exc:
        return CheckResult(ok=False, message=f"redis unavailable ({type(exc).__name__})")
    finally:
        if client is not None:
            client.close()
    return CheckResult(ok=True, latency_ms=_elapsed_ms(started))


def check_storage() -> CheckResult:
    settings = get_settings()
    started = time.perf_counter()
    if settings.storage_backend != "local":
        return CheckResult(
            ok=False, message=f"unsupported storage backend ({settings.storage_backend})"
        )
    root = Path(settings.storage_local_root).expanduser()
    try:
        root.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=root, prefix=".health-", delete=True) as handle:
            handle.write(b"ok")
    except OSError as exc:
        return CheckResult(ok=False, message=f"storage not writable ({type(exc).__name__})")
    return CheckResult(ok=True, latency_ms=_elapsed_ms(started))


def check_llm_config() -> CheckResult:
    settings = get_settings()
    started = time.perf_counter()
    missing: list[str] = []
    if not settings.llm_base_url:
        missing.append("LLM_BASE_URL")
    if settings.llm_api_key is None or not settings.llm_api_key.get_secret_value().strip():
        missing.append("LLM_API_KEY")
    if not settings.llm_model_chat:
        missing.append("LLM_MODEL_CHAT")
    if not settings.llm_model_embed:
        missing.append("LLM_MODEL_EMBED")
    if not settings.llm_embed_dim or settings.llm_embed_dim <= 0:
        missing.append("LLM_EMBED_DIM")
    if missing:
        return CheckResult(ok=False, message="missing or invalid: " + ", ".join(missing))
    if settings.llm_provider != "openai_compatible":
        return CheckResult(
            ok=False, message=f"unsupported LLM_PROVIDER ({settings.llm_provider})"
        )
    return CheckResult(ok=True, latency_ms=_elapsed_ms(started))


def run_readiness_checks() -> dict[str, CheckResult]:
    """固定顺序返回四个检查项。"""
    return {
        "database": check_database(),
        "redis": check_redis(),
        "storage": check_storage(),
        "llm_config": check_llm_config(),
    }
