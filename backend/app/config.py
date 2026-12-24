"""配置：全部从环境变量读取，本地可通过 .env 覆盖（.env 不入库）。

变量清单为架构设计师确认的最终名单，不再保留 APP_NAME（服务标识用 Compose service 名）、
SECRET_KEY（令牌密钥统一叫 JWT_SECRET）等旧名。
"""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # ---- 运行环境 ----
    app_env: Literal["development", "test", "production"] = "development"
    app_version: str = "0.1.0"
    app_base_url: str = "http://127.0.0.1:8000"
    app_timezone: str = "Asia/Shanghai"
    log_level: str = "INFO"
    log_format: Literal["text", "json"] = "text"
    enable_api_docs: bool = True
    cors_allowed_origins: str = ""
    trusted_hosts: str = ""

    # ---- 数据库 ----
    database_url: str
    db_pool_size: int = 5
    db_pool_timeout_seconds: float = 5.0
    db_echo: bool = False

    # ---- Redis ----
    redis_url: str

    # ---- 鉴权参数（本阶段仅落配置，不实现登录）----
    jwt_secret: SecretStr
    jwt_algorithm: str = "HS256"
    jwt_access_ttl_seconds: int = 1800
    auth_password_min_length: int = 10
    auth_login_max_failures: int = 5
    auth_login_lockout_seconds: int = 900

    # ---- Argon2id ----
    argon2_time_cost: int = 3
    argon2_memory_cost_kib: int = 65536

    # ---- 外部模型 ----
    llm_provider: str = "openai_compatible"
    # 以下为「可能未配置」项，由 /health/ready 的 llm_config 检查报告缺失情况
    llm_base_url: str | None = None
    llm_api_key: SecretStr | None = None
    llm_model_chat: str | None = None
    llm_model_embed: str | None = None
    llm_embed_dim: int | None = None
    llm_connect_timeout_seconds: float = 5.0
    llm_timeout_seconds: float = 30.0
    llm_max_retries: int = 3
    llm_max_concurrency: int = 4

    # ---- 存储 ----
    storage_backend: str = "local"
    storage_local_root: str = "./var/storage"
    storage_max_upload_bytes: int = Field(10 * 1024 * 1024, ge=1)
    upload_allowed_mime_types: str = "image/png,image/jpeg,application/pdf"

    # ---- 业务算法版本 ----
    proficiency_algorithm_version: str = "v1"

    @property
    def cors_origins_list(self) -> list[str]:
        return [item.strip() for item in self.cors_allowed_origins.split(",") if item.strip()]

    @property
    def trusted_hosts_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts.split(",") if item.strip()]

    @property
    def allowed_upload_mime_types(self) -> list[str]:
        return [item.strip() for item in self.upload_allowed_mime_types.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
