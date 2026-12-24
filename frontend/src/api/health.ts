import { READY_CHECK_KEYS } from '../types/health'
import type {
  FailureKind,
  HealthPayload,
  LoadResult,
  ReadyCheck,
  ReadyPayload,
} from '../types/health'

/** 后端基地址来自 Vite 环境变量，未配置时走同源请求 */
export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').trim().replace(/\/+$/, '')

/** 请求超时阈值：超过即判定为「超时」，与网络失败区分 */
export const REQUEST_TIMEOUT_MS = 5000

export const API_BASE_URL_LABEL = API_BASE_URL || '同源（未设置 VITE_API_BASE_URL）'

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value)
}

function isBasePayload(body: Record<string, unknown>): boolean {
  return (
    typeof body.status === 'string' &&
    typeof body.version === 'string' &&
    typeof body.time === 'string' &&
    typeof body.uptime_seconds === 'number'
  )
}

export function isHealthPayload(value: unknown): value is HealthPayload {
  if (!isRecord(value) || !isBasePayload(value)) return false
  return value.status === 'ok' || value.status === 'degraded'
}

function isReadyCheck(value: unknown): value is ReadyCheck {
  if (!isRecord(value) || typeof value.ok !== 'boolean') return false
  if (value.latency_ms !== undefined && typeof value.latency_ms !== 'number') return false
  if (value.message !== undefined && typeof value.message !== 'string') return false
  return true
}

export function isReadyPayload(value: unknown): value is ReadyPayload {
  if (!isRecord(value) || !isBasePayload(value)) return false
  if (value.status !== 'ready' && value.status !== 'not_ready') return false
  if (!isRecord(value.checks)) return false
  const checks: Record<string, unknown> = value.checks
  return READY_CHECK_KEYS.every((key) => isReadyCheck(checks[key]))
}

async function requestJson<T>(
  path: string,
  validate: (value: unknown) => value is T,
): Promise<LoadResult<T>> {
  const startedAt = performance.now()
  const controller = new AbortController()
  const timer = window.setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS)

  const fail = (kind: FailureKind, message: string, httpStatus?: number): LoadResult<T> => ({
    phase: 'failure',
    kind,
    message,
    httpStatus,
    elapsedMs: Math.round(performance.now() - startedAt),
  })

  try {
    const response = await fetch(`${API_BASE_URL}${path}`, {
      method: 'GET',
      headers: { Accept: 'application/json' },
      cache: 'no-store',
      signal: controller.signal,
    })
    const elapsedMs = Math.round(performance.now() - startedAt)

    // 只有 200 与 503 在契约内：503 是「有数据可展示的未就绪」，不是网络错误
    if (response.status !== 200 && response.status !== 503) {
      return {
        phase: 'failure',
        kind: 'http',
        httpStatus: response.status,
        message: `HTTP ${response.status}${response.statusText ? ` ${response.statusText}` : ''}`,
        elapsedMs,
      }
    }

    let body: unknown
    try {
      body = await response.json()
    } catch {
      return {
        phase: 'failure',
        kind: 'invalid',
        httpStatus: response.status,
        message: '响应体不是合法 JSON',
        elapsedMs,
      }
    }

    if (!validate(body)) {
      return {
        phase: 'failure',
        kind: 'invalid',
        httpStatus: response.status,
        message: '响应体字段与约定的健康检查契约不一致',
        elapsedMs,
      }
    }

    if (response.status === 503) {
      return { phase: 'not_ready', data: body, httpStatus: 503, elapsedMs }
    }
    return { phase: 'success', data: body, httpStatus: 200, elapsedMs }
  } catch (error) {
    if (error instanceof DOMException && error.name === 'AbortError') {
      return fail('timeout', `请求超过 ${REQUEST_TIMEOUT_MS} ms 未返回，已中止`)
    }
    if (error instanceof TypeError) {
      return fail('network', '无法建立连接：后端不可达，或跨域（CORS）被拒绝')
    }
    return fail('network', error instanceof Error ? error.message : String(error))
  } finally {
    window.clearTimeout(timer)
  }
}

export function fetchHealth(): Promise<LoadResult<HealthPayload>> {
  return requestJson('/health', isHealthPayload)
}

export function fetchReady(): Promise<LoadResult<ReadyPayload>> {
  return requestJson('/health/ready', isReadyPayload)
}
