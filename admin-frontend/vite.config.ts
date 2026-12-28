import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'
import { loadEnv } from 'vite'

// Trình duyệt chỉ gọi cùng origin; Vite chuyển tiếp sang API. Nhờ vậy API không phải mở CORS cho header
// Authorization (tests/test_cors.py khóa điều này). Khi triển khai thật, reverse proxy cần làm việc tương tự.
export default defineConfig(({ mode }) => {
  const target = loadEnv(mode, import.meta.dirname, 'ADMIN_').ADMIN_API_TARGET || 'http://127.0.0.1:8000'
  const proxy = { '/api': { target, changeOrigin: true }, '/health': { target, changeOrigin: true } }
  return {
    plugins: [react()],
    server: { host: '127.0.0.1', port: 5174, strictPort: true, proxy },
    preview: { host: '127.0.0.1', port: 5174, strictPort: true, proxy },
    test: { environment: 'jsdom', setupFiles: './src/test/setup.ts', css: { modules: { classNameStrategy: 'non-scoped' } } },
  }
})
