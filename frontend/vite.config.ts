import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

// Host 固定为 127.0.0.1，便于本机/云桌面预览；端口 5173 为 Vite 默认值。
export default defineConfig({
  plugins: [vue()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    strictPort: true,
  },
})
