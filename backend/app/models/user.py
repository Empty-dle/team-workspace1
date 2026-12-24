"""
用户表（按架构设计师 2026-12-24 口径）。

- password_hash：text NOT NULL（本阶段无第三方登录，可空等于允许无口令账号）
- display_name：varchar(64) NOT NULL，长度 1–64
- status：varchar(16) NOT NULL DEFAULT 'active'，取值 active / disabled
- last_login_at：timestamptz NULL，仅成功登录时写
- email：入库前 trim + 转小写，varchar(320) NOT NULL UNIQUE
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, String, Text, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, validates

from app.models.base import Base


class User(Base):
    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint("status IN ('active', 'disabled')", name="status_allowed"),
        CheckConstraint(
            "char_length(display_name) BETWEEN 1 AND 64", name="display_name_length"
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        server_default=text("gen_random_uuid()"),
    )
    email: Mapped[str] = mapped_column(String(320), nullable=False, unique=True)
    password_hash: Mapped[str] = mapped_column(Text, nullable=False)
    display_name: Mapped[str] = mapped_column(String(64), nullable=False)
    status: Mapped[str] = mapped_column(
        String(16), nullable=False, server_default=text("'active'")
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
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

    @validates("email")
    def _normalize_email(self, key: str, value: str) -> str:
        """入库前 trim + 转小写，避免大小写/空格造成的重复账号。"""
        return value.strip().lower()
