/**
 * 健康检查接口的类型定义，字段严格对齐任务给出的契约：
 * GET /health        -> 200 { status: ok|degraded, version, time, uptime_seconds }
 * GET /health/ready  -> 200 / 503 { status: ready|not_ready, version, time, uptime_seconds, checks }
 * checks 固定四个键：database / redis / storage / llm_config
 */

export type HealthStatus = 'ok' | 'degraded'
export type ReadyStatus = 'ready' | 'not_ready'

export const READY_CHECK_KEYS = ['database', 'redis', 'storage', 'llm_config'] as const

export type ReadyCheckKey = (typeof READY_CHECK_KEYS)[number]

export const READY_CHECK_LABELS: Record<ReadyCheckKey, string> = {
  database: '数据库',
  redis: 'Redis',
  storage: '对象存储',
  llm_config: '模型配置',
}

export interface HealthPayload {
  status: HealthStatus
  version: string
  time: string
  uptime_seconds: number
}

export interface ReadyCheck {
  ok: boolean
  latency_ms?: number
  message?: string
}

export interface ReadyPayload {
  status: ReadyStatus
  version: string
  time: string
  uptime_seconds: number
  checks: Record<ReadyCheckKey, ReadyCheck>
}

/** 失败类型：用于把网络失败、超时、其他 HTTP 状态、响应体异常分开 */
export type FailureKind = 'timeout' | 'network' | 'http' | 'invalid'

export type LoadResult<T> =
  | {
      phase: 'success'
      data: T
      httpStatus: 200
      elapsedMs: number
    }
  | {
      /** HTTP 503 且响应体结构合法：后端明确告知未就绪，数据仍可展示 */
      phase: 'not_ready'
      data: T
      httpStatus: 503
      elapsedMs: number
    }
  | {
      phase: 'failure'
      kind: FailureKind
      message: string
      httpStatus?: number
      elapsedMs: number
    }
