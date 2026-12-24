# api/ 接口契约说明

契约本体：[openapi.yaml](openapi.yaml)（OpenAPI 3.0.3）。**本文件只解释协作方式与约定，不重复定义字段**——字段有冲突时以 `openapi.yaml` 为准。

契约负责人：架构设计师。前端与后端**不得私改**本目录任何文件。

## 一、阅读方式

- 在线预览：任意 Swagger UI / Redoc / Stoplight 打开 `openapi.yaml` 即可；也可以 `npx @redocly/cli preview-docs api/openapi.yaml` 本地起一个文档站（仅本地，不提交产物）。
- 校验：`npx @redocly/cli lint api/openapi.yaml`（第 2 阶接入 CI，本阶段人工校验）。

## 二、定义状态标记（重要）

| 标记 | 含义 | 能否直接开发 |
| --- | --- | --- |
| 无标记 | 正式定义：字段、错误码、状态码均可用 | 可以 |
| `x-status: skeleton` | 骨架：只锁定资源名、字段名、错误码，行为写「后续阶段细化」 | **不可以**，等对应阶段出正式版 |

第 1 阶正式定义的范围（无标记）：`GET /health`、`GET /health/ready`、`POST /api/v1/auth/register`、`POST /api/v1/auth/login`、`GET /api/v1/auth/me`。

其余资源（documents / memories / review-items / proficiency）为骨架，`x-phase` 标注预计阶段（2 或 3）。骨架字段已与 [docs/03-数据模型](../docs/03-数据模型.md) 对齐，避免后续返工。

## 三、鉴权

- 方式：`Authorization: Bearer <access_token>`，JWT（HS256），默认有效期 7200 秒。
- 令牌载荷只含 `sub`（用户 id）、`iat`、`exp`、`jti`；**不含邮箱、角色、口令任何片段**。
- 本阶段不做 refresh token、不做登出黑名单：过期即重新登录。理由与风险见 [决策记录 001](../docs/decisions/001-技术选型.md)。
- 密钥只从环境变量 `JWT_SECRET` 读取（见 [docs/06](../docs/06-环境变量清单.md)），不写进仓库与日志。
- **当前用户一律从令牌取**。任何接口都不接受 `user_id` 参数；出现这种需求先找架构设计师改契约。

## 四、错误码

统一响应体：

```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "邮箱或口令错误",
    "details": [],
    "request_id": "6f1c2f4a9b7e4c1d"
  }
}
```

| HTTP | code | 场景 | 前端处理建议 |
| --- | --- | --- | --- |
| 400 | `VALIDATION_ERROR` | 字段校验失败，`details` 给出字段级原因 | 表单内联报错 |
| 401 | `UNAUTHORIZED` | 未带令牌 / 令牌无效 / 已过期 | 清本地令牌，跳登录 |
| 401 | `INVALID_CREDENTIALS` | 登录时邮箱或口令错误 | 提示「邮箱或口令错误」，不提示哪个错 |
| 403 | `ACCOUNT_DISABLED` | 账号被禁用 | 提示联系管理员 |
| 403 | `FORBIDDEN` | 已登录但无权限执行（当前仅预留） | 提示无权限 |
| 404 | `NOT_FOUND` | 资源不存在**或不属于当前用户** | 提示不存在，不回退猜测 |
| 409 | `EMAIL_ALREADY_EXISTS` | 注册时邮箱已占用 | 提示去登录 |
| 409 | `DUPLICATE_DOCUMENT` | 同一用户重复上传相同内容且未走「返回已存在」分支 | 提示已存在 |
| 413 | `PAYLOAD_TOO_LARGE` | 文件超过 50MB | 提示压缩或拆分 |
| 415 | `UNSUPPORTED_MEDIA_TYPE` | 文件类型不在白名单 | 提示支持的类型 |
| 429 | `RATE_LIMITED` | 触发限流，响应头带 `Retry-After` | 倒计时后重试 |
| 502 | `LLM_UPSTREAM_ERROR` | 上游模型服务失败（骨架阶段预留） | 提示稍后重试，可重试 |
| 500 | `TASK_FAILED` | 后台任务失败（解析等） | 提示失败原因摘要，可重试 |
| 500 | `INTERNAL_ERROR` | 未预期异常 | 提示并给出 `request_id` |
| 503 | `SERVICE_UNAVAILABLE` | 依赖不可用或正在发布 | 提示维护中 |

新增错误码的流程：改 `openapi.yaml` 的 `ErrorCode` 枚举 → 在本表加一行 → 升契约版本 → 广播。

## 五、分页、时间与幂等

- **分页**：`page`（从 1 开始）+ `page_size`（默认 20，上限 100），响应 `{items, meta:{page, page_size, total}}`。不用游标分页：数据量级小，页码可直接支撑前端分页器。
- **时间**：请求与响应一律 RFC 3339 UTC（`2026-01-15T12:00:00Z`）。前端按用户本地时区展示，服务端不做时区推断。
- **排序**：列表默认「创建时间倒序」；复习项队列默认「`due_at` 升序」。骨架阶段已锁定，改排序需改契约。
- **幂等**：写操作凡可能因网络重试重复提交的，都带 `client_request_id`（UUID）：作答提交 `POST .../reviews` 必带；上传按 `sha256` 天然幂等。重复请求返回首次结果，不重复计分（对应口径 C4）。

## 六、请求 ID 与可观测

- 服务端为每个请求生成 `X-Request-Id`（响应头）并写入日志；错误体里的 `request_id` 与之相同。
- 前端报错提示中带上 `request_id`，便于后端按日志定位；日志中不出现口令、令牌、`LLM_API_KEY`、文件内容。

## 七、变更流程（契约纪律）

1. **谁改**：只有架构设计师改 `api/`。
2. **怎么改**：先写变更说明（改了什么、为什么、影响谁），再改 `openapi.yaml`，同步 `info.version`，必要时补一条 [docs/decisions](../docs/decisions) 记录。
3. **兼容规则**：
   - 允许（不改版本号）：新增可选字段、新增错误码、新增接口。
   - 需升 minor 并广播：字段改名、枚举加值、必填变可选。
   - 需升 major 并双写过渡：字段删除、必填新增、语义变更、错误码语义变更。
4. **广播对象**：产品原型师、前端、后端、测试，一处不漏；测试按新契约补用例。
5. **发现矛盾**：前端/后端不得自行放宽或兜底，上报架构设计师，由契约解决。

## 八、第 1 阶可验收的请求示例

```bash
# 存活
curl -s http://localhost:8000/health

# 就绪（依赖检查，不调用真实模型）
curl -s http://localhost:8000/health/ready

# 注册
curl -s -X POST http://localhost:8000/api/v1/auth/register \
  -H 'Content-Type: application/json' \
  -d '{"email":"learner@example.com","password":"Passw0rd123","display_name":"小明"}'

# 登录
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H 'Content-Type: application/json' \
  -d '{"email":"learner@example.com","password":"Passw0rd123"}' | jq -r .access_token)

# 当前用户
curl -s http://localhost:8000/api/v1/auth/me -H "Authorization: Bearer $TOKEN"
```

验收关注点（测试侧）：

1. 注册重复邮箱返回 409 `EMAIL_ALREADY_EXISTS`；邮箱大小写不同视为同一账号。
2. 登录错误口令返回 401 `INVALID_CREDENTIALS`，且响应体不泄露账号是否存在。
3. 令牌缺失/篡改/过期返回 401 `UNAUTHORIZED`；错误体含 `request_id`，响应头 `X-Request-Id` 一致。
4. `/health` 不访问数据库（可在数据库停机时仍返回 200）；`/health/ready` 在数据库停机时返回 503 且 `checks.database.ok=false`。
5. 所有响应中不出现口令、`password_hash`、令牌密钥。
