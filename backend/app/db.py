"""数据库连接：SQLAlchemy 2.x 同步引擎 + psycopg3 驱动。"""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.config import get_settings

settings = get_settings()

# 建连超时固定 5 秒，避免半开连接拖住请求
CONNECT_TIMEOUT_SECONDS = 5

engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    pool_size=settings.db_pool_size,
    pool_timeout=settings.db_pool_timeout_seconds,
    connect_args={"connect_timeout": CONNECT_TIMEOUT_SECONDS},
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_session() -> Iterator[Session]:
    """FastAPI 依赖：按请求提供会话。"""
    with SessionLocal() as session:
        yield session
