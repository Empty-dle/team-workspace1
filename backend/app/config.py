"""配置：全部从环境变量读取，本地可通过 .env 覆盖（.env 不入库）。"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # 服务基本信息
    app_name: str = "team-workspace1-backend"
    app_version: str = "0.1.0"
    app_env: str = "local"
    app_host: str = "127.0.0.1"
    app_port: int = 8000
    log_level: str = "INFO"

    # 数据库（必填，不设默认值，避免误连到非预期库）
    database_url: str
    db_echo: bool = False
    db_pool_size: int = 5
    db_pool_max_overflow: int = 5
    db_pool_timeout: float = 5.0
    db_pool_recycle: int = 1800
    db_connect_timeout: int = 5

    # 就绪检查
    ready_timeout_seconds: float = 2.0


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
