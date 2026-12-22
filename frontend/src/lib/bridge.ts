import type { WidgetConfig } from './config'

/** Giao thức với public/embed.js: iframe gửi `ready`/`close`, trang ngoài gửi `open`. */
const CHANNEL = 'epu-chat'

export function postToHost(config: WidgetConfig, type: 'ready' | 'close'): void {
  if (!config.embedded || window.parent === window) return
  // Trang file:// không có origin hợp lệ nên phải dùng "*"; thông điệp không chứa dữ liệu hội thoại.
  window.parent.postMessage({ channel: CHANNEL, type }, config.hostOrigin ?? '*')
}

export function onHostOpen(config: WidgetConfig, handler: () => void): () => void {
  const listener = (ev: MessageEvent) => {
    if (ev.source !== window.parent || ev.data?.channel !== CHANNEL || ev.data.type !== 'open') return
    if (config.hostOrigin && ev.origin !== config.hostOrigin) return
    handler()
  }
  window.addEventListener('message', listener)
  return () => window.removeEventListener('message', listener)
}
