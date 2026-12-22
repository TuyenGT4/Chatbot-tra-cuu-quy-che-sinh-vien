import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// Hai cổng này nằm trong CORS_ORIGINS mặc định của API; đổi cổng thì phải đổi cả biến đó.
export default defineConfig({
  base: './', // cho phép đặt bản build ở thư mục con bất kỳ
  plugins: [react()],
  server: { host: '127.0.0.1', port: 5173, strictPort: true },
  preview: { host: '127.0.0.1', port: 8080, strictPort: true },
})
