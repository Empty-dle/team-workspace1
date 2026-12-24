"""模型注册入口：Alembic 与业务代码统一从此处导入。"""

from app.models.base import Base
from app.models.user import User

__all__ = ["Base", "User"]
