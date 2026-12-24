"""账号最小闭环：注册、登录、查当前用户。"""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import settings
from app.db import get_db
from app.models import STATUS_ACTIVE, User
from app.schemas.auth import LoginRequest, RegisterRequest, TokenResponse, UserResponse
from app.security.passwords import hash_password, verify_dummy, verify_password
from app.security.tokens import TokenError, create_access_token, decode_access_token

router = APIRouter(prefix="/auth", tags=["auth"])

_bearer = HTTPBearer(auto_error=False)

# 仅防御性上限，避免超长输入放大 Argon2 开销
_PASSWORD_MAX_LENGTH = 128


def _error(status_code: int, code: str, message: str, headers: dict | None = None) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message}, headers=headers)


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(payload: RegisterRequest, db: Session = Depends(get_db)) -> User:
    if len(payload.password) < settings.auth_password_min_length:
        raise _error(
            422,
            "PASSWORD_TOO_SHORT",
            f"口令长度至少 {settings.auth_password_min_length} 位",
        )
    if len(payload.password) > _PASSWORD_MAX_LENGTH:
        raise _error(
            422,
            "PASSWORD_TOO_LONG",
            f"口令长度不能超过 {_PASSWORD_MAX_LENGTH} 位",
        )

    exists = db.scalar(select(User.id).where(User.email == payload.email))
    if exists is not None:
        raise _error(status.HTTP_409_CONFLICT, "EMAIL_TAKEN", "邮箱已被注册")

    user = User(
        email=payload.email,
        password_hash=hash_password(payload.password),
        display_name=payload.display_name,
        status=STATUS_ACTIVE,
        last_login_at=None,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        # 并发注册穿透前置查询时由唯一约束兜底，仍返回可判定错误
        db.rollback()
        raise _error(status.HTTP_409_CONFLICT, "EMAIL_TAKEN", "邮箱已被注册") from None
    db.refresh(user)
    return user


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == payload.email))
    if user is None:
        verify_dummy(payload.password)
        raise _error(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "邮箱或口令不正确")

    if not verify_password(user.password_hash, payload.password):
        raise _error(status.HTTP_401_UNAUTHORIZED, "INVALID_CREDENTIALS", "邮箱或口令不正确")

    if user.status != STATUS_ACTIVE:
        raise _error(status.HTTP_403_FORBIDDEN, "ACCOUNT_DISABLED", "账号已被禁用")

    user.last_login_at = datetime.now(timezone.utc)
    db.commit()

    token, ttl = create_access_token(user.id)
    return TokenResponse(access_token=token, expires_in=ttl)


@router.get("/me", response_model=UserResponse)
def me(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None or not credentials.credentials:
        raise _error(
            status.HTTP_401_UNAUTHORIZED,
            "NOT_AUTHENTICATED",
            "缺少 Bearer 令牌",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if credentials.scheme.lower() != "bearer":
        raise _error(status.HTTP_401_UNAUTHORIZED, "INVALID_TOKEN", "令牌格式不正确")

    try:
        user_id = decode_access_token(credentials.credentials)
    except TokenError:
        raise _error(
            status.HTTP_401_UNAUTHORIZED,
            "INVALID_TOKEN",
            "令牌无效或已过期",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None

    user = db.get(User, user_id)
    if user is None:
        raise _error(status.HTTP_401_UNAUTHORIZED, "INVALID_TOKEN", "令牌对应的用户不存在")
    return user
