"""进程配置：全部来自环境变量，凭据不落代码。"""

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # 数据源：生产默认 PostgreSQL（psycopg3），本地验证可覆盖为 sqlite:///...
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/app"

    # 令牌
    jwt_secret: str
    jwt_algorithm: str = "HS256"
    jwt_access_ttl_seconds: int = 3600

    # 口令
    argon2_time_cost: int = 3
    argon2_memory_cost_kib: int = 65536
    auth_password_min_length: int = 8

    # 本阶段只读配置，登录失败锁定未实现
    auth_login_max_failures: int = 5

    @field_validator("jwt_algorithm")
    @classmethod
    def _only_hmac(cls, v: str) -> str:
        allowed = {"HS256", "HS384", "HS512"}
        if v not in allowed:
            raise ValueError(f"JWT_ALGORITHM 仅支持 {sorted(allowed)}，当前 {v!r}")
        return v

    @field_validator("jwt_access_ttl_seconds", "auth_password_min_length")
    @classmethod
    def _positive(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("必须为正整数")
        return v


settings = Settings()
