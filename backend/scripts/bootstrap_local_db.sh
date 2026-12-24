#!/usr/bin/env bash
# 本地开发库准备：确保 PostgreSQL 在跑，并幂等创建 app 角色与 appdb 库。
# 生产环境不适用；生产库与凭据由部署运维管理。
set -euo pipefail

HOST="${PGHOST:-127.0.0.1}"
PORT="${PGPORT:-5432}"
DB_USER="${PGUSER:-app}"
DB_NAME="${PGDATABASE:-appdb}"
DB_PASSWORD="${PGPASSWORD:-app}"
SQL_FILE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/bootstrap_local_db.sql"

# 应用账号已能连上目标库时，无需再做初始化
if PGPASSWORD="$DB_PASSWORD" psql -h "$HOST" -p "$PORT" -U "$DB_USER" -d "$DB_NAME" \
    -tAc "select 1" >/dev/null 2>&1; then
    echo "  数据库连接可用（${DB_USER}@${HOST}:${PORT}/${DB_NAME}），跳过初始化"
    exit 0
fi

if pg_isready -q -h "$HOST" -p "$PORT"; then
    echo "  PostgreSQL 已在 ${HOST}:${PORT} 运行"
else
    if command -v pg_ctlcluster >/dev/null 2>&1 && sudo -n true 2>/dev/null; then
        echo "  启动本机 PostgreSQL 集群 ..."
        sudo -n pg_ctlcluster 17 main start
        for _ in $(seq 1 20); do
            pg_isready -q -h "$HOST" -p "$PORT" && break
            sleep 1
        done
    fi
fi

if ! pg_isready -q -h "$HOST" -p "$PORT"; then
    echo "  [失败] ${HOST}:${PORT} 上没有可用的 PostgreSQL，请先启动数据库" >&2
    exit 1
fi

# 有免密 sudo 时用 postgres 系统用户在本地 socket 上执行（peer 认证，不走 TCP 密码）；
# SQL 通过 stdin 传入，避免 postgres 用户读不到工作区文件
if sudo -n true 2>/dev/null; then
    sudo -n -u postgres psql -v ON_ERROR_STOP=1 -q <"$SQL_FILE"
else
    PGPASSWORD="${PGPASSWORD_SUPERUSER:-}" psql -h "$HOST" -p "$PORT" -U postgres \
        -v ON_ERROR_STOP=1 -q <"$SQL_FILE"
fi

echo "  本地库就绪：${DB_NAME}（owner=${DB_USER}）"
