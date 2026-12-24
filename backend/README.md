# 后端骨架（第 1 阶：地基与指标口径基线）

FastAPI + SQLAlchemy 2.x + PostgreSQL 的最小可运行骨架：服务能起、健康检查可用、数据库连得上并完成首次迁移。
账号业务接口（注册、登录等）不在本次范围。

## 1. 前置条件

- Python 3.11+（本地验证环境为 3.13.5）
- PostgreSQL 13+（本地验证环境为 17.12），`psql` / `pg_isready` 在 PATH 中
- Redis 5+（本地验证环境为 7.x），就绪检查会 `PING` 一次
- 首次启动需要能创建本地库：本机有免密 `sudo` 时脚本会自动创建 `app` 角色与 `appdb` 库；没有则先手动建好库

## 2. 一条命令启动

```bash
make up
# 等价于：./backend/scripts/dev_up.sh
```

脚本依次做：建 `.venv` 并装依赖 → 若无 `.env` 则从 `.env.example` 生成 → 确保本地库存在 → `alembic upgrade head` → 启动 uvicorn。

默认监听 `http://127.0.0.1:8000`（可用 `BIND_HOST` / `BIND_PORT` 覆盖，这两个是部署层参数，不是应用环境变量），接口文档 `/docs`。
库已由他人/运维准备好时可 `SKIP_DB_BOOTSTRAP=1 make up`。

## 3. 健康检查

| 方法 | 路径 | 说明 | 成功 | 失败 |
| --- | --- | --- | --- | --- |
| GET | `/health` | 存活探针，不查数据库/Redis | 200 | 进程关停时 503 + 统一错误体 |
| GET | `/health/ready` | 就绪探针，四项检查 | 200 `ready` | 503 `not_ready`，响应体结构与 200 一致 |

`/health` 字段：`status`（`ok` / `degraded`）、`version`、`time`（RFC 3339 UTC）、`uptime_seconds`；`env` 为可选字段，前端不得依赖。

`/health/ready` 的 `checks` 固定四个键：`database` / `redis` / `storage` / `llm_config`。每项结构：

```json
{"ok": true, "latency_ms": 25.64, "message": null}
```

失败时 `ok:false` 并给 `message`，不带连接串、密钥与堆栈；`llm_config` 只校验环境变量齐全，不发起真实模型调用。

成功与未就绪示例：

```json
{"status":"ready","version":"0.1.0","time":"2026-12-24T06:23:59.523Z","uptime_seconds":31.462,"env":"development",
 "checks":{"database":{"ok":true,"latency_ms":25.64,"message":null},"redis":{"ok":true,"latency_ms":0.94,"message":null},
 "storage":{"ok":true,"latency_ms":1.05,"message":null},"llm_config":{"ok":true,"latency_ms":0.01,"message":null}}}
```

```json
{"status":"not_ready","version":"0.1.0","time":"2026-12-24T06:24:05.343Z","uptime_seconds":37.282,"env":"development",
 "checks":{"database":{"ok":false,"latency_ms":null,"message":"database unavailable (OperationalError)"},
 "redis":{"ok":true,"latency_ms":0.78,"message":null},"storage":{"ok":true,"latency_ms":0.84,"message":null},
 "llm_config":{"ok":true,"latency_ms":0.01,"message":null}}}
```

关停期间 `/health` 返回 503 与统一错误体：

```json
{"error":{"code":"SERVICE_SHUTTING_DOWN","message":"service is shutting down"},"time":"2026-12-24T06:23:59.465Z"}
```

冒烟测试：`./backend/scripts/smoke_test.sh [base_url]`。

## 4. 环境变量

全部从环境变量读取，最终名单与占位值见 [.env.example](.env.example)；`.env` 已加入 `.gitignore`，不入库。

- 密钥类：`DATABASE_URL`、`REDIS_URL`、`JWT_SECRET`、`LLM_API_KEY`，由部署运维注入，仓库不存真实值。
- 服务标识沿用 Compose 的 service 名（`backend`），没有 `APP_NAME`；令牌密钥叫 `JWT_SECRET`；应用侧只认 `DATABASE_URL`，`POSTGRES_USER/PASSWORD/DB` 只给 PG 容器用。
- `APP_ENV` 取 `development` / `test` / `production`；`ENABLE_API_DOCS=false` 时关闭 `/docs`、`/redoc`、`/openapi.json`。
- `LOG_FORMAT` 取 `text` / `json`。
- `CORS_ALLOWED_ORIGINS`、`TRUSTED_HOSTS`、`UPLOAD_ALLOWED_MIME_TYPES` 为逗号分隔；前两者留空则不启用对应中间件。

## 5. 数据库与迁移

- 迁移目录 `backend/alembic/`，唯一迁移 `0001_baseline` 建 `users` 表。
- `users`：`id uuid pk`、`email varchar(320) NOT NULL UNIQUE`（应用层 trim + 小写）、`password_hash text NOT NULL`、`display_name varchar(64) NOT NULL`（CHECK 长度 1–64）、`status varchar(16) NOT NULL DEFAULT 'active'`（CHECK `active`/`disabled`）、`last_login_at timestamptz NULL`、`created_at` / `updated_at timestamptz NOT NULL`。
- 口令哈希：Argon2id（[passwords.py](app/security/passwords.py)），`time_cost=ARGON2_TIME_COST`、`memory_cost=ARGON2_MEMORY_COST_KIB`、`parallelism=1`、`hash_len=32`、盐 16 字节由库生成。

```bash
alembic upgrade head                       # 应用迁移
alembic current                            # 当前版本
alembic revision --autogenerate -m "描述"   # 模型变更后生成新迁移
alembic downgrade -1                       # 回退一步
```

## 6. 与架构文档的偏差

任务指定的架构产物（`docs/02-技术选型.md`、`api/openapi.yaml`、`docs/03-数据模型.md`、`docs/06-环境变量清单.md`）不在本仓库任何分支中，仓库只有 `README.md` 与初始提交；因此接口字段、表结构与变量名先按架构设计师口述口径实现，契约文件仍由架构设计师产出，落地后按契约对齐。
