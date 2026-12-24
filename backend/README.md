# 后端骨架（第 1 阶：地基与指标口径基线）

FastAPI + SQLAlchemy 2.x + PostgreSQL 的最小可运行骨架，只做三件事：服务能起、健康检查可用、数据库连得上并完成首次迁移。
账号业务接口（注册、登录等）不在本次范围。

## 1. 前置条件

- Python 3.11+（本地验证环境为 3.13.5）
- PostgreSQL 13+（本地验证环境为 17.12），`psql` / `pg_isready` 在 PATH 中
- 首次启动需要能创建本地库：本机有免密 `sudo` 时脚本会自动创建 `app` 角色与 `appdb` 库；没有则先手动建好库，再执行启动脚本

## 2. 一条命令启动

```bash
make up
# 等价于：./backend/scripts/dev_up.sh
```

脚本依次做：建 `.venv` 并装依赖 → 若无 `.env` 则从 `.env.example` 生成 → 确保本地库存在 → `alembic upgrade head` → 启动 uvicorn。

默认监听 `http://127.0.0.1:8000`，接口文档 `/docs`。

跳过本地库初始化（库已由他人/运维准备好时）：

```bash
SKIP_DB_BOOTSTRAP=1 make up
```

## 3. 健康检查

| 方法 | 路径 | 说明 | 成功 | 失败 |
| --- | --- | --- | --- | --- |
| GET | `/health` | 存活探针，不访问数据库 | 200 | — |
| GET | `/health/ready` | 就绪探针，执行 `SELECT 1` 探测数据库 | 200 | 503 |

成功响应示例：

```json
{"status":"ok","service":"team-workspace1-backend","version":"0.1.0","env":"local"}
```

```json
{"status":"ready","service":"team-workspace1-backend","version":"0.1.0","env":"local",
 "checks":{"database":{"status":"ok","latency_ms":26.15,"error":null}}}
```

数据库不可用时就绪检查返回 503：

```json
{"status":"not_ready","service":"team-workspace1-backend","version":"0.1.0","env":"local",
 "checks":{"database":{"status":"error","latency_ms":null,
 "error":"OperationalError: connection failed: connection to server at \"127.0.0.1\", port 5432 failed: Connection refused"}}}
```

## 4. 环境变量

全部从环境变量读取，示例见 [.env.example](.env.example)；`.env` 已加入 `.gitignore`，不入库。

| 变量 | 必填 | 默认值 | 说明 |
| --- | --- | --- | --- |
| `DATABASE_URL` | 是 | 无 | `postgresql+psycopg://user:pass@host:port/db`，无默认值以免误连 |
| `APP_NAME` / `APP_ENV` | 否 | `team-workspace1-backend` / `local` | 服务标识，出现在健康检查响应中 |
| `APP_HOST` / `APP_PORT` | 否 | `127.0.0.1` / `8000` | 监听地址与端口 |
| `LOG_LEVEL` | 否 | `INFO` | 日志级别 |
| `DB_ECHO` | 否 | `false` | 是否打印 SQL |
| `DB_POOL_SIZE` / `DB_POOL_MAX_OVERFLOW` / `DB_POOL_TIMEOUT` / `DB_POOL_RECYCLE` | 否 | `5` / `5` / `5` / `1800` | 连接池参数 |
| `DB_CONNECT_TIMEOUT` | 否 | `5` | 建连超时（秒） |
| `READY_TIMEOUT_SECONDS` | 否 | `2` | 就绪检查预留超时（秒） |

## 5. 数据库与迁移

- 迁移目录 `backend/alembic/`，首个迁移 `0001_baseline` 建 `users` 表（`id/email/password_hash/is_active/created_at/updated_at`）。
- 常用命令（在 `backend/` 下执行，已激活 `.venv`）：

```bash
alembic upgrade head          # 应用迁移
alembic current               # 查看当前版本
alembic revision --autogenerate -m "描述"   # 模型变更后生成新迁移
alembic downgrade -1          # 回退一步
```

`users` 表是最小可迁移基线，字段以数据模型文档为准，后续通过新迁移调整，不直接改 `0001_baseline`。

## 6. 实测记录（2026-12-24）

环境：Linux 容器，Python 3.13.5，PostgreSQL 17.12（本机 127.0.0.1:5432），uvicorn 单进程。

```text
[1/5] 准备 Python 虚拟环境与依赖
[2/5] 准备 .env
[3/5] 准备本地开发库
  数据库连接可用（app@127.0.0.1:5432/appdb），跳过初始化
[4/5] 执行数据库迁移
INFO  [alembic.runtime.migration] Running upgrade  -> 0001_baseline, initial baseline: users
[5/5] 启动服务 http://127.0.0.1:8000
INFO:     Started server process [11692]
2026-12-24 14:17:07,707 INFO    [app.main] service started name=team-workspace1-backend version=0.1.0 env=local db=postgresql+psycopg://app:***@127.0.0.1:5432/appdb
INFO:     Application startup complete.
INFO:     Uvicorn running on http://127.0.0.1:8000 (Press CTRL+C to quit)
```

`GET /health` → 200，`GET /health/ready` → 200（`latency_ms` 26.15）；停掉数据库后 `/health/ready` → 503 且 `/health` 仍 200，重启数据库后自动恢复 200。

## 7. 与架构文档的偏差（待架构设计师补充）

任务描述的架构产物在当前仓库的两个分支（`main`、`trae/agent-35afb01b67979d0a`）中均不存在，仓库只有 `README.md` 与初始提交。因此按任务给的最小描述实现，以下内容非最终契约：

1. `docs/02-技术选型.md` 缺失 → 按任务指定 FastAPI + SQLAlchemy（同步 Session）+ PostgreSQL，驱动选用 psycopg3（`postgresql+psycopg`）。
2. `api/openapi.yaml` 缺失 → `/health`、`/health/ready` 的路径、状态码与响应字段为本次自定实现（见第 3 节），**未**在仓库创建 `api/openapi.yaml`，契约文件仍由架构设计师产出，落地后按契约对齐。
3. `docs/03-数据模型.md` 缺失 → `users` 表仅最小基线，`password_hash` 允许为空、未定哈希算法，待数据模型文档确认后新增迁移。
4. `docs/06-环境变量清单.md` 缺失 → 变量名与默认值为本次自定（见第 4 节），以清单为准对齐。
