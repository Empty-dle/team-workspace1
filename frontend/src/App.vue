<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import HealthCard from './components/HealthCard.vue'
import ReadyCard from './components/ReadyCard.vue'
import StatusBadge from './components/StatusBadge.vue'
import { API_BASE_URL_LABEL, REQUEST_TIMEOUT_MS, fetchHealth, fetchReady } from './api/health'
import { formatClock } from './utils/format'
import type { HealthPayload, LoadResult, ReadyPayload } from './types/health'

const health = ref<LoadResult<HealthPayload> | null>(null)
const ready = ref<LoadResult<ReadyPayload> | null>(null)
const loading = ref(false)
const lastRefreshedAt = ref<Date | null>(null)

async function refresh() {
  loading.value = true
  try {
    // 两个探针互不影响：一个失败时另一个仍照常展示
    const [healthResult, readyResult] = await Promise.all([fetchHealth(), fetchReady()])
    health.value = healthResult
    ready.value = readyResult
    lastRefreshedAt.value = new Date()
  } finally {
    loading.value = false
  }
}

onMounted(refresh)

const overall = computed(() => {
  if (!health.value && !ready.value) {
    return { tone: 'info' as const, label: '请求中', text: '正在请求后端健康检查接口…' }
  }
  const results = [health.value, ready.value].filter((item): item is NonNullable<typeof item> => item !== null)
  const failures = results.filter((item) => item.phase === 'failure')
  if (failures.length > 0) {
    const labels = [
      ...new Set(
        failures.map((item) =>
          item.phase === 'failure'
            ? { timeout: '请求超时', network: '连接失败', http: '接口异常', invalid: '响应异常' }[item.kind]
            : '',
        ),
      ),
    ]
    return {
      tone: 'danger' as const,
      label: '不可用',
      text: `健康检查请求失败（${labels.join('、')}），后端可能未启动、不可达或响应超时。`,
    }
  }
  const notReady = results.some(
    (item) =>
      item.phase === 'not_ready' ||
      (item.phase === 'success' && 'checks' in item.data && Object.values(item.data.checks).some((check) => !check.ok)) ||
      (item.phase === 'success' && item.data.status !== 'ok' && item.data.status !== 'ready'),
  )
  if (notReady) {
    return {
      tone: 'warning' as const,
      label: '未就绪 / 降级',
      text: '后端可访问，但至少一项依赖检查未通过或自报降级，详见右侧检查项。',
    }
  }
  return { tone: 'success' as const, label: '正常', text: '服务存活且就绪检查全部通过。' }
})

const lastRefreshLabel = computed(() =>
  lastRefreshedAt.value ? formatClock(lastRefreshedAt.value) : '—',
)
</script>

<template>
  <div class="page">
    <header class="page__head">
      <div>
        <p class="eyebrow">第 1 阶 · 地基与指标口径基线</p>
        <h1>系统状态</h1>
        <p class="subtitle">
          实时调用后端 <code>/health</code> 与 <code>/health/ready</code>，区分「正常 / 未就绪（503）」与「网络失败 / 超时」。
        </p>
      </div>
      <el-button type="primary" size="large" :loading="loading" @click="refresh">刷新</el-button>
    </header>

    <section class="overview" :class="`tone-${overall.tone}`">
      <div class="overview__main">
        <StatusBadge :tone="overall.tone" :label="overall.label" pulse />
        <span class="overview__text">{{ overall.text }}</span>
      </div>
      <dl class="overview__meta">
        <div>
          <dt>API 基地址</dt>
          <dd><code>{{ API_BASE_URL_LABEL }}</code></dd>
        </div>
        <div>
          <dt>超时阈值</dt>
          <dd>{{ REQUEST_TIMEOUT_MS }} ms</dd>
        </div>
        <div>
          <dt>最近刷新</dt>
          <dd>{{ lastRefreshLabel }}</dd>
        </div>
      </dl>
    </section>

    <main class="cards">
      <HealthCard :result="health" :loading="loading" />
      <ReadyCard :result="ready" :loading="loading" />
    </main>

    <footer class="page__foot">
      页面不内置任何兜底数据，全部字段来自后端实时响应。HTTP 503 按「未就绪但有数据」渲染，与网络失败、超时分开展示。
    </footer>
  </div>
</template>
