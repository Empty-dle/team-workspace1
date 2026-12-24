#!/usr/bin/env bash
# 账号最小闭环冒烟：9 个场景，真实 HTTP 请求，逐条打印请求、状态码与响应体。
# 用法：DATABASE_URL=... JWT_SECRET=... BASE_URL=http://127.0.0.1:8010 ./scripts/smoke_test.sh
set -uo pipefail

BASE_URL="${BASE_URL:-http://127.0.0.1:8000}"
PY="${PY:-python3}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$ROOT${PYTHONPATH:+:$PYTHONPATH}"

if [[ -z "${DATABASE_URL:-}" || -z "${JWT_SECRET:-}" ]]; then
  echo "缺少 DATABASE_URL / JWT_SECRET（须与服务进程一致）" >&2
  exit 2
fi

SUFFIX="$(date +%s)"
EMAIL="smoke.${SUFFIX}@example.com"
DISABLED_EMAIL="disabled.${SUFFIX}@example.com"
PASSWORD="Passw0rd!${SUFFIX}"
SHORT="short"

pass=0
fail=0
BODY_FILE="$(mktemp)"

call() { # 名称 预期状态码 方法 路径 请求体 授权头
  local name="$1" expected="$2" method="$3" path="$4" body="${5:-}" auth="${6:-}"
  local args=(-sS -o "$BODY_FILE" -w '%{http_code}' -X "$method" "$BASE_URL$path")
  [[ -n "$body" ]] && args+=(-H 'Content-Type: application/json' --data-binary "$body")
  [[ -n "$auth" ]] && args+=(-H "Authorization: $auth")
  local code
  code="$(curl "${args[@]}")"

  echo
  echo "### $name"
  echo "> $method $path"
  # 证据留痕也不回显明文口令
  [[ -n "$body" ]] && echo "> body: ${body//$PASSWORD/<redacted>}"
  [[ -n "$auth" ]] && echo "> header: Authorization: $auth"
  echo "< HTTP $code"
  echo "< $(cat "$BODY_FILE")"
  if [[ "$code" == "$expected" ]]; then
    pass=$((pass + 1)); echo "PASS"
  else
    fail=$((fail + 1)); echo "FAIL（预期 $expected）"
  fi
}

json_field() { "$PY" -c 'import json,sys; print(json.load(open(sys.argv[1]))[sys.argv[2]])' "$BODY_FILE" "$1"; }

echo "BASE_URL=$BASE_URL  EMAIL=$EMAIL  PASSWORD=<redacted>"

# 1 注册成功
call "注册成功" 201 POST /auth/register \
  "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\",\"display_name\":\"冒烟用户\"}"

# 2 重复邮箱（大小写与首尾空格变体，验证入库归一化后仍判重）
DUP_EMAIL="  ${EMAIL^^}  "
call "重复邮箱（大写+空格变体）" 409 POST /auth/register \
  "{\"email\":\"$DUP_EMAIL\",\"password\":\"$PASSWORD\"}"

# 3 口令过短（AUTH_PASSWORD_MIN_LENGTH 默认 8）
call "口令过短" 422 POST /auth/register \
  "{\"email\":\"short.${SUFFIX}@example.com\",\"password\":\"$SHORT\"}"

# 4 登录成功
call "登录成功" 200 POST /auth/login \
  "{\"email\":\"$EMAIL\",\"password\":\"$PASSWORD\"}"
TOKEN="$(json_field access_token)"
echo "> 取得访问令牌（截断显示）: ${TOKEN:0:24}..."

# 5 错误口令
call "错误口令" 401 POST /auth/login \
  "{\"email\":\"$EMAIL\",\"password\":\"wrong-${PASSWORD}\"}"

# 6 禁用账号被拒：先注册一个账号，再直接改库置为 disabled（阶段内无管理接口）
call "预置：注册待禁用账号" 201 POST /auth/register \
  "{\"email\":\"$DISABLED_EMAIL\",\"password\":\"$PASSWORD\"}"
"$PY" - "$DISABLED_EMAIL" <<'PY'
import sys
from sqlalchemy import select
from app.db import SessionLocal
from app.models import User

email = sys.argv[1]
with SessionLocal() as db:
    user = db.scalar(select(User).where(User.email == email))
    assert user is not None, f"未找到 {email}"
    user.status = "disabled"
    db.commit()
print(f"> 已将 {email} 置为 status=disabled")
PY
call "禁用账号登录被拒" 403 POST /auth/login \
  "{\"email\":\"$DISABLED_EMAIL\",\"password\":\"$PASSWORD\"}"

# 7 带令牌查当前用户
call "带令牌查当前用户" 200 GET /auth/me "" "Bearer $TOKEN"

# 8 不带令牌
call "不带令牌查当前用户" 401 GET /auth/me

# 9 伪造令牌（非本服务签名密钥）
FORGED="$("$PY" -c 'import jwt,time; print(jwt.encode({"sub":"00000000-0000-0000-0000-000000000000","typ":"access","iat":int(time.time()),"exp":int(time.time())+600}, "forged-secret-not-ours", algorithm="HS256"))')"
call "伪造令牌被拒" 401 GET /auth/me "" "Bearer $FORGED"

rm -f "$BODY_FILE"
echo
echo "==== 结果：PASS=$pass FAIL=$fail ===="
[[ "$fail" -eq 0 ]]
