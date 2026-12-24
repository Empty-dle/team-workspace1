<script setup lang="ts">
defineProps<{
  tone: 'success' | 'warning' | 'danger' | 'info'
  label: string
  pulse?: boolean
}>()
</script>

<template>
  <span class="status-badge" :class="`is-${tone}`">
    <span class="status-badge__dot" :class="{ 'is-pulsing': pulse }" />
    {{ label }}
  </span>
</template>

<style scoped>
.status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  font-size: 12px;
  font-weight: 600;
  line-height: 18px;
  white-space: nowrap;
  border: 1px solid transparent;
}

.status-badge__dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: currentColor;
}

.status-badge__dot.is-pulsing {
  animation: badge-pulse 1.8s ease-in-out infinite;
}

.is-success {
  color: #0f7b4f;
  background: #e9f8f0;
  border-color: #b6e8cf;
}

.is-warning {
  color: #a35b00;
  background: #fff5e6;
  border-color: #ffd9a3;
}

.is-danger {
  color: #b42318;
  background: #fdeceb;
  border-color: #f7c3be;
}

.is-info {
  color: #2f4bd8;
  background: #eef1ff;
  border-color: #c9d2ff;
}

@keyframes badge-pulse {
  0%,
  100% {
    opacity: 1;
    transform: scale(1);
  }
  50% {
    opacity: 0.45;
    transform: scale(0.82);
  }
}
</style>
