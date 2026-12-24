#!/usr/bin/env bash
# 健康检查冒烟测试：只读，不改数据库/配置。用法：./scripts/smoke_test.sh [base_url]
set -euo pipefail

BASE_URL="${1:-http://127.0.0.1:8000}"

echo "== GET ${BASE_URL}/health =="
curl -sS -w "\nHTTP %{http_code}\n" "${BASE_URL}/health"

echo "== GET ${BASE_URL}/health/ready =="
curl -sS -w "\nHTTP %{http_code}\n" "${BASE_URL}/health/ready"
