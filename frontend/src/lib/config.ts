const DEFAULT_API_BASE = 'http://127.0.0.1:8000'
const DEFAULT_TITLE = 'Tra cứu quy chế EPU'

export interface WidgetConfig {
  apiBase: string
  title: string
  /** Đang chạy trong iframe của embed.js: hiện nút đóng và bật postMessage. */
  embedded: boolean
  /** Origin trang ngoài; `null` khi trang mở bằng file:// (origin "null"). */
  hostOrigin: string | null
}

/** Chỉ nhận http/https, bỏ `/` cuối; giá trị sai trả `null`. */
export function normalizeHttpUrl(value: string | null | undefined): string | null {
  if (!value) return null
  try {
    const url = new URL(value)
    if (url.protocol !== 'http:' && url.protocol !== 'https:') return null
    return (url.origin + url.pathname).replace(/\/+$/, '')
  } catch {
    return null
  }
}

/** Thứ tự ưu tiên địa chỉ API: `?api=` → VITE_API_BASE_URL → mặc định. */
export function readConfig(search: string, envApiBase?: string): WidgetConfig {
  const q = new URLSearchParams(search)
  const host = normalizeHttpUrl(q.get('host'))
  return {
    apiBase: normalizeHttpUrl(q.get('api')) ?? normalizeHttpUrl(envApiBase) ?? DEFAULT_API_BASE,
    title: q.get('title')?.trim() || DEFAULT_TITLE,
    embedded: q.get('embed') === '1',
    hostOrigin: host && new URL(host).origin,
  }
}
