"""口令哈希：Argon2id（argon2-cffi PasswordHasher）。

参数按架构口径：time_cost=ARGON2_TIME_COST（默认 3）、memory_cost=ARGON2_MEMORY_COST_KIB
（默认 65536 KiB）、parallelism=1、hash_len=32、盐 16 字节由库随机生成。
明文只在调用栈内出现：不落库、不进日志、不进响应。
"""

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError

from app.config import get_settings

PARALLELISM = 1
HASH_LEN = 32
SALT_LEN = 16

_hasher: PasswordHasher | None = None


def get_hasher() -> PasswordHasher:
    global _hasher
    if _hasher is None:
        settings = get_settings()
        _hasher = PasswordHasher(
            time_cost=settings.argon2_time_cost,
            memory_cost=settings.argon2_memory_cost_kib,
            parallelism=PARALLELISM,
            hash_len=HASH_LEN,
            salt_len=SALT_LEN,
        )
    return _hasher


def hash_password(plain_password: str) -> str:
    """返回 Argon2id 编码串（$argon2id$...），直接写入 users.password_hash。"""
    return get_hasher().hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """校验口令；哈希格式非法或口令不符都返回 False，不向上抛内部细节。"""
    try:
        return get_hasher().verify(password_hash, plain_password)
    except (VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    """参数变更后可据此在登录成功时升级哈希。"""
    return get_hasher().check_needs_rehash(password_hash)
