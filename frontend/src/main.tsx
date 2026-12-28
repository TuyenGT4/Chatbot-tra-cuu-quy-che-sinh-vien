import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import { readConfig } from './lib/config'
import './index.css'

const config = readConfig(window.location.search, {
  apiBase: import.meta.env.VITE_API_BASE_URL,
  allowedOrigins: import.meta.env.VITE_ALLOWED_API_ORIGINS,
  dev: import.meta.env.DEV,
})

// Mở trực tiếp (WebView): iOS không co trang khi bàn phím ảo mở, nên lấy chiều cao vùng nhìn thấy.
// Trong iframe thì embed.js đã co khung.
const viewport = window.visualViewport
if (!config.embedded && viewport) {
  const fit = () => {
    if (viewport.scale <= 1.01) document.documentElement.style.setProperty('--app-height', `${viewport.height}px`)
  }
  viewport.addEventListener('resize', fit)
  fit()
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <App config={config} />
  </StrictMode>,
)
