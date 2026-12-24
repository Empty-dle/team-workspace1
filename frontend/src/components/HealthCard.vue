<script setup lang="ts">
import { computed } from 'vue'
import StatusBadge from './StatusBadge.vue'
import { formatServerTime, formatUptime } from '../utils/format'
import type { HealthPayload, LoadResult } from '../types/health'

const props = defineProps<{
  result: LoadResult<HealthPayload> | null
  loading: boolean
}>()

const FAILURE_LABELS = {
  timeout: '请求超时',
  network: '连接失败',
  http: '接口异常',
  invalid: '响应异常',
} as const

const data = computed<HealthPayload | null>(() => {
  const result = props.result
  if (!result) return null
  return result.phase === 'success' || result.phase === 'not_ready' ? result.data : null
})

const failure = computed(() => (props.result?.phase === 'failure' ? props.result : null))

const view = computed(() => {
  const result = props.result
  if (!result) {
    return { tone: 'info' as const, label: props.loading ? '请求中' : '未请求', hint: '' }
  }
  if (result.phase === 'not_ready') {
    return {
      tone: 'warning' as const,
      label: '未就绪（HTTP 503）',
      hint: '存活接口返回 503，后端自报未就绪，页面仍然展示响应体。',
    }
  }
  if (result.phase === 'success') {
    return result.data.status === 'ok'
      ? {
          tone: 'success' as const,
          label: '正常',
          hint: '后端自报 status=ok，进程存活。',
        }
      : {
          tone: 'warning' as const,
          label: '降级',
          hint: '后端自报 status=degraded，进程存活但存在降级项。',
        }
  }
  return {
    tone: 'danger' as const,
    label: FAILURE_LABELS[result.kind],
    hint: '',
  }
})

const httpLabel = computed(() => {
  const result = props.result
  if (!result) return '—'
  return result.phase === 'failure' ? (result.httpStatus ? String(result.httpStatus) : '无响应') : String(result.httpStatus)
})
</script>

<template>
  <article class="card">
    <header class="card__head">
      <div>
        <div class="card__title-row">
          <h2>服务健康</h2>
          <code class="card__path">GET /health</code>
        </div>
        <p class="card__caption">存活探针 · 进程是否在运行</p>
      </div>
      <StatusBadge :tone="view.tone" :label="view.label" />
    </header>

    <el-skeleton v-if="!result && loading" :rows="4" animated />

    <template v-else-if="data">
      <el-descriptions :column="2" border size="default" class="card__desc">
        <el-descriptions-item label="后端自报状态">
          <code>{{ data.status }}</code>
        </el-descriptions-item>
        <el-descriptions-item label="版本">{{ data.version }}</el-descriptions-item>
        <el-descriptions-item label="服务端时间">{{ formatServerTime(data.time) }}</el-descriptions-item>
        <el-descriptions-item label="运行时长">{{ formatUptime(data.uptime_seconds) }}</el-descriptions-item>
      </el-descriptions>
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
