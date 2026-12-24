"""
用户表（最小可迁移基线）。

字段来源说明：docs/03-数据模型.md 在本仓库中不存在，因此按「最小可迁移基线」建表，
仅覆盖骨架验证所需字段。正式字段（如手机号、昵称、软删除、审计列等）以架构设计师
发布的数据模型文档为准，届时由新的迁移文件调整，不直接改本迁移。
"""

import uuid
from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    # 待架构确认密码哈希算法（argon2/bcrypt）后再约束非空与算法标识
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_active: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=text("true")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )
