#!/usr/bin/env bash
# 一条命令起本地后端骨架：建虚拟环境 → 装依赖 → 生成 .env → 准备本地库 → 迁移 → 启动服务。
set -euo pipefail

BACKEND_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BACKEND_DIR"

PYTHON_BIN="${PYTHON_BIN:-python3}"
VENV_DIR="${BACKEND_DIR}/.venv"

echo "[1/5] 准备 Python 虚拟环境与依赖"
if [ ! -x "${VENV_DIR}/bin/python" ]; then
    "${PYTHON_BIN}" -m venv "${VENV_DIR}"
fi
"${VENV_DIR}/bin/pip" install --quiet --upgrade pip
"${VENV_DIR}/bin/pip" install --quiet -r requirements.txt

echo "[2/5] 准备 .env"
if [ ! -f .env ]; then
    cp .env.example .env
    echo "  已从 .env.example 生成 .env（本地开发占位值）"
fi

set -a
# shellcheck disable=SC1091
. ./.env
set +a

# 监听地址属于部署层参数，不占应用环境变量名；容器里由 Compose/uvicorn 参数决定
BIND_HOST="${BIND_HOST:-127.0.0.1}"
BIND_PORT="${BIND_PORT:-8000}"

echo "[3/5] 准备本地开发库"
if [ "${SKIP_DB_BOOTSTRAP:-0}" = "1" ]; then
    echo "  按 SKIP_DB_BOOTSTRAP=1 跳过"
else
    ./scripts/bootstrap_local_db.sh
fi

echo "[4/5] 执行数据库迁移"
"${VENV_DIR}/bin/alembic" upgrade head

echo "[5/5] 启动服务 http://${BIND_HOST}:${BIND_PORT}"
exec "${VENV_DIR}/bin/uvicorn" app.main:app \
    --host "${BIND_HOST}" \
    --port "${BIND_PORT}" \
    --log-level "$(echo "${LOG_LEVEL}" | tr '[:upper:]' '[:lower:]')"
