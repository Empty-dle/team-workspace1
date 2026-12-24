"""口令：Argon2id 哈希与校验。明文只在此模块入参处短暂存在，不落库、不记日志。"""

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

from app.config import settings

_hasher = PasswordHasher(
    time_cost=settings.argon2_time_cost,
    memory_cost=settings.argon2_memory_cost_kib,
    parallelism=1,
    hash_len=32,
    salt_len=16,
    type=Type.ID,  # Argon2id
)

# 账号不存在时也跑一次同代价校验，避免用响应时间枚举邮箱
_DUMMY_HASH = _hasher.hash("dummy-password-for-timing-equalization")


def hash_password(plain: str) -> str:
    return _hasher.hash(plain)


def verify_password(password_hash: str, plain: str) -> bool:
    try:
        return _hasher.verify(password_hash, plain)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def verify_dummy(plain: str) -> None:
    try:
        _hasher.verify(_DUMMY_HASH, plain)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        pass
