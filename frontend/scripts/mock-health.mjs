#!/usr/bin/env node
/**
 * 本地 mock 后端（仅用于前端验证，不是后端实现）
 * 严格按任务给出的契约返回 /health 与 /health/ready，支持 CORS。
 *
 * 用法：
 *   MOCK_MODE=ok        node scripts/mock-health.mjs   # 全部正常
 *   MOCK_MODE=degraded  node scripts/mock-health.mjs   # /health 自报 degraded
 *   MOCK_MODE=not_ready node scripts/mock-health.mjs   # /health/ready 返回 503，redis + llm_config 失败
 *   MOCK_MODE=slow      node scripts/mock-health.mjs   # 延迟 8s，用于验证前端超时
 * 其他环境变量：MOCK_PORT（默认 8000）、MOCK_DELAY_MS（额外延迟毫秒）
 */
import { createServer } from 'node:http'

const mode = process.env.MOCK_MODE ?? 'ok'
const port = Number(process.env.MOCK_PORT ?? 8000)
const delayMs = Number(process.env.MOCK_DELAY_MS ?? (mode === 'slow' ? 8000 : 0))
const startedAt = Date.now()

const checksByMode = {
  ok: {
    database: { ok: true, latency_ms: 3, message: 'postgres 连接正常' },
    redis: { ok: true, latency_ms: 1, message: 'PING -> PONG' },
    storage: { ok: true, latency_ms: 12, message: 'bucket 可写' },
    llm_config: { ok: true, message: '模型配置已加载' },
  },
  degraded: {
    database: { ok: true, latency_ms: 4, message: 'postgres 连接正常' },
    redis: { ok: true, latency_ms: 2, message: 'PING -> PONG' },
    storage: { ok: true, latency_ms: 9, message: 'bucket 可写' },
    llm_config: { ok: true, message: '模型配置已加载' },
  },
  not_ready: {
    database: { ok: true, latency_ms: 5, message: 'postgres 连接正常' },
    redis: { ok: false, message: '连接被拒绝：127.0.0.1:6379' },
    storage: { ok: true, latency_ms: 18, message: 'bucket 可写' },
    llm_config: { ok: false, message: '环境变量 LLM_API_KEY 未配置' },
  },
  slow: {
    database: { ok: true, latency_ms: 6, message: 'postgres 连接正常' },
    redis: { ok: true, latency_ms: 2, message: 'PING -> PONG' },
    storage: { ok: true, latency_ms: 11, message: 'bucket 可写' },
    llm_config: { ok: true, message: '模型配置已加载' },
  },
}

const base = () => ({
  version: '0.1.0-mock',
  time: new Date().toISOString(),
  uptime_seconds: (Date.now() - startedAt) / 1000,
})

const server = createServer(async (req, res) => {
  res.setHeader('Access-Control-Allow-Origin', '*')
  res.setHeader('Access-Control-Allow-Methods', 'GET, OPTIONS')
  res.setHeader('Access-Control-Allow-Headers', 'Accept, Content-Type')
  res.setHeader('Cache-Control', 'no-store')

  if (req.method === 'OPTIONS') {
    res.writeHead(204).end()
    return
  }

  if (delayMs > 0) {
    await new Promise((resolve) => setTimeout(resolve, delayMs))
  }

  const url = new URL(req.url ?? '/', `http://${req.headers.host}`)
  const send = (status, body) => {
    res.writeHead(status, { 'Content-Type': 'application/json; charset=utf-8' })
    res.end(JSON.stringify(body))
  }

  if (url.pathname === '/health') {
    send(200, {
      status: mode === 'degraded' ? 'degraded' : 'ok',
      ...base(),
    })
    return
  }

  if (url.pathname === '/health/ready') {
    const notReady = mode === 'not_ready'
    send(notReady ? 503 : 200, {
      status: notReady ? 'not_ready' : 'ready',
      ...base(),
      checks: checksByMode[mode] ?? checksByMode.ok,
    })
    return
  }

  send(404, { detail: 'not found' })
})

server.listen(port, '127.0.0.1', () => {
  console.log(`[mock-health] listening on http://127.0.0.1:${port} mode=${mode} delay=${delayMs}ms`)
})
