<script setup lang="ts">
import { computed } from 'vue'
import StatusBadge from './StatusBadge.vue'
import { formatServerTime, formatUptime } from '../utils/format'
import { READY_CHECK_KEYS, READY_CHECK_LABELS } from '../types/health'
import type { LoadResult, ReadyCheck, ReadyPayload } from '../types/health'

const props = defineProps<{
  result: LoadResult<ReadyPayload> | null
  loading: boolean
}>()

const FAILURE_LABELS = {
  timeout: '请求超时',
  network: '连接失败',
  http: '接口异常',
  invalid: '响应异常',
} as const

const data = computed<ReadyPayload | null>(() => {
  const result = props.result
  if (!result) return null
  return result.phase === 'success' || result.phase === 'not_ready' ? result.data : null
})

const failure = computed(() => (props.result?.phase === 'failure' ? props.result : null))

const failingChecks = computed(() => {
  const payload = data.value
  if (!payload) return []
  return READY_CHECK_KEYS.filter((key) => !payload.checks[key].ok).map((key) => ({
    key,
    label: READY_CHECK_LABELS[key],
    message: payload.checks[key].message,
  }))
})

const view = computed(() => {
  const result = props.result
  if (!result) {
    return { tone: 'info' as const, label: props.loading ? '请求中' : '未请求', hint: '' }
  }
  if (result.phase === 'not_ready') {
    return {
      tone: 'warning' as const,
      label: '未就绪（HTTP 503）',
      hint: '后端以 HTTP 503 返回了完整的就绪响应体。这是「未就绪但有数据」，不是网络错误。',
    }
  }
  if (result.phase === 'success') {
    if (result.data.status === 'not_ready') {
      return {
        tone: 'warning' as const,
        label: '未就绪（HTTP 200）',
        hint: '响应体 status=not_ready 但 HTTP 状态为 200，与契约（未就绪应为 503）不一致，请上报契约负责人确认。',
      }
    }
    if (failingChecks.value.length > 0) {
      return {
        tone: 'warning' as const,
        label: '就绪但检查项异常',
        hint: '响应体 status=ready 但存在 ok=false 的检查项，与契约语义不一致，请上报契约负责人确认。',
      }
    }
    return {
      tone: 'success' as const,
      label: '已就绪',
      hint: '四项依赖检查全部通过，后端自报 status=ready。',
    }
  }
  return { tone: 'danger' as const, label: FAILURE_LABELS[result.kind], hint: '' }
})

const httpLabel = computed(() => {
  const result = props.result
  if (!result) return '—'
  return result.phase === 'failure' ? (result.httpStatus ? String(result.httpStatus) : '无响应') : String(result.httpStatus)
})

function latencyText(check: ReadyCheck): string {
  return typeof check.latency_ms === 'number' ? `${check.latency_ms} ms` : '—'
}
</script>

<template>
  <article class="card">
    <header class="card__head">
      <div>
        <div class="card__title-row">
          <h2>就绪检查</h2>
          <code class="card__path">GET /health/ready</code>
        </div>
        <p class="card__caption">依赖就绪探针 · 数据库 / Redis / 存储 / 模型配置</p>
      </div>
      <StatusBadge :tone="view.tone" :label="view.label" />
    </header>

    <el-skeleton v-if="!result && loading" :rows="5" animated />

    <template v-else-if="data">
      <el-descriptions :column="2" border size="default" class="card__desc">
        <el-descriptions-item label="后端自报状态">
          <code>{{ data.status }}</code>
        </el-descriptions-item>
        <el-descriptions-item label="版本">{{ data.version }}</el-descriptions-item>
        <el-descriptions-item label="服务端时间">{{ formatServerTime(data.time) }}</el-descriptions-item>
        <el-descriptions-item label="运行时长">{{ formatUptime(data.uptime_seconds) }}</el-descriptions-item>
      </el-descriptions>

      <el-alert
        v-if="failingChecks.length"
        type="warning"
        :title="`${failingChecks.length} 项检查未通过，服务判定为未就绪`"
        :closable="false"
        show-icon
        class="card__alert"
      >
        <ul class="failure-list">
          <li v-for="check in failingChecks" :key="check.key">
            <strong>{{ check.label }}</strong>
            <code>{{ check.key }}</code>
            ：{{ check.message || '后端未提供 message' }}
          </li>
        </ul>
      </el-alert>

      <ul class="checks">
        <li
          v-for="key in READY_CHECK_KEYS"
          :key="key"
          class="check"
          :class="{ 'is-bad': !data.checks[key].ok }"
        >
          <div class="check__name">
            <span>{{ READY_CHECK_LABELS[key] }}</span>
            <code>{{ key }}</code>
          </div>
          <StatusBadge
            :tone="data.checks[key].ok ? 'success' : 'danger'"
            :label="data.checks[key].ok ? 'ok:true' : 'ok:false'"
          />
          <span class="check__latency">{{ latencyText(data.checks[key]) }}</span>
          <span class="check__message">{{ data.checks[key].message || '—' }}</span>
        </li>
      </ul>

      <p class="card__hint">{{ view.hint }}</p>
    </template>

    <el-alert
      v-else-if="failure"
      :type="view.tone === 'danger' ? 'error' : 'warning'"
      :title="`${view.label}：${failure.message}`"
      :description="`失败类型 ${failure.kind}${failure.httpStatus ? ` · HTTP ${failure.httpStatus}` : ''} · 前端耗时 ${failure.elapsedMs} ms`"
      :closable="false"
      show-icon
    />

    <footer v-if="result" class="card__foot">
      <span>HTTP {{ httpLabel }}</span>
      <span>前端耗时 {{ result.elapsedMs }} ms</span>
    </footer>
  </article>
</template>
