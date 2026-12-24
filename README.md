# team-workspace1

## 账号最小闭环（后端）

接口（路径与错误码为暂定口径，待架构设计师在 `api/openapi.yaml` 确认）：

- `POST /auth/register` → 201 用户对象；`EMAIL_TAKEN` 409、`PASSWORD_TOO_SHORT` 422
- `POST /auth/login` → 200 `{access_token, token_type, expires_in}`；`INVALID_CREDENTIALS` 401、`ACCOUNT_DISABLED` 403
- `GET /auth/me` → 200 用户对象；`NOT_AUTHENTICATED` / `INVALID_TOKEN` 401

错误响应体统一为 `{"detail": {"code": "...", "message": "..."}}`。

### 本地启动

```bash
pip install -r requirements.txt
export DATABASE_URL="postgresql+psycopg://postgres:postgres@localhost:5432/app"
export JWT_SECRET="<至少 32 字节的随机串>"
alembic upgrade head
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

其余配置项见 `.env.example`（`JWT_ALGORITHM`、`JWT_ACCESS_TTL_SECONDS`、`ARGON2_TIME_COST`、`ARGON2_MEMORY_COST_KIB`、`AUTH_PASSWORD_MIN_LENGTH`；`AUTH_LOGIN_MAX_FAILURES` 本阶段只读取、未实现）。

### 验证

```bash
DATABASE_URL=... JWT_SECRET=... BASE_URL=http://127.0.0.1:8010 ./scripts/smoke_test.sh
```

脚本覆盖 10 个断言场景（注册、重复邮箱、口令过短、登录、错误口令、禁用账号、带令牌查当前用户、无令牌、伪造令牌等），逐条打印请求、状态码与响应体。
