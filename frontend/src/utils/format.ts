const dateTimeFormatter = new Intl.DateTimeFormat('zh-CN', {
  timeZone: 'Asia/Shanghai',
  year: 'numeric',
  month: '2-digit',
  day: '2-digit',
  hour: '2-digit',
  minute: '2-digit',
  second: '2-digit',
  hour12: false,
})

/** 服务端时间统一按 Asia/Shanghai 展示，解析失败时原样返回 */
export function formatServerTime(value: string): string {
  const date = new Date(value)
  if (Number.isNaN(date.getTime())) return value
  return dateTimeFormatter.format(date)
}

export function formatClock(date: Date): string {
  return dateTimeFormatter.format(date)
}

/** 秒 -> 「3 天 04:12:09」这类可读时长 */
export function formatUptime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '—'
  const total = Math.floor(seconds)
  const days = Math.floor(total / 86400)
  const hours = Math.floor((total % 86400) / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const secs = total % 60
  const clock = [hours, minutes, secs].map((n) => String(n).padStart(2, '0')).join(':')
  return days > 0 ? `${days} 天 ${clock}` : clock
}
