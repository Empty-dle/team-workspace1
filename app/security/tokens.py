"""令牌：JWT 签发与解析。身份只从令牌的 sub 取，其余声明不可信。"""

import uuid
from datetime import datetime, timedelta, timezone

import jwt

from app.config import settings


class TokenError(Exception):
    """令牌缺失、格式错误、签名不符或已过期。"""


def create_access_token(user_id: uuid.UUID) -> tuple[str, int]:
    ttl = settings.jwt_access_ttl_seconds
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "typ": "access",
        "iat": int(now.timestamp()),
        "exp": now + timedelta(seconds=ttl),
    }
    token = jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)
    return token, ttl


def decode_access_token(token: str) -> uuid.UUID:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub"]},
        )
    except jwt.PyJWTError as exc:
        raise TokenError(str(exc)) from exc

    if payload.get("typ") != "access":
        raise TokenError("token type mismatch")
    try:
        return uuid.UUID(str(payload["sub"]))
    except (ValueError, TypeError, KeyError) as exc:
        raise TokenError("invalid subject") from exc
