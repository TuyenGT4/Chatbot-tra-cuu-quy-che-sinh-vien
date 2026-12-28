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

export interface WidgetEnv {
  /** VITE_API_BASE_URL */
  apiBase?: string
  /** VITE_ALLOWED_API_ORIGINS: các origin khác mà `?api=` được trỏ tới, cách nhau bằng dấu phẩy. */
  allowedOrigins?: string
  dev?: boolean
}

const LOOPBACK_ORIGIN = /^http:\/\/(localhost|127\.0\.0\.1)(?=:|$)/

/**
 * `?api=` do người tạo link đặt, nên chỉ nhận origin đã khai báo lúc build. Nếu nhận mọi địa chỉ, một link lạ có thể
 * khiến widget gửi mã phiên và câu hỏi của sinh viên tới máy chủ khác.
 */
function resolveApiBase(requested: string | null, env: WidgetEnv): string {
  const fallback = normalizeHttpUrl(env.apiBase) ?? DEFAULT_API_BASE
  if (!requested) return fallback
  // Khi dev, localhost và 127.0.0.1 cùng cổng được coi là một
  const originOf = (url: string) => {
    const { origin } = new URL(url)
    return env.dev ? origin.replace(LOOPBACK_ORIGIN, 'http://127.0.0.1') : origin
  }
  const allowed = [fallback, ...(env.allowedOrigins ?? '').split(',').map((o) => normalizeHttpUrl(o.trim()))]
    .filter((url) => url !== null)
    .map(originOf)
  const url = normalizeHttpUrl(requested)
  if (url && allowed.includes(originOf(url))) return url
  console.warn('[epu-chat] Bỏ qua ?api= vì địa chỉ không nằm trong danh sách cho phép; dùng API mặc định.')
  return fallback
}

/** Địa chỉ API: `?api=` nếu được phép → VITE_API_BASE_URL → mặc định. */
export function readConfig(search: string, env: WidgetEnv = {}): WidgetConfig {
  const q = new URLSearchParams(search)
  const host = normalizeHttpUrl(q.get('host'))
  return {
    apiBase: resolveApiBase(q.get('api'), env),
    title: q.get('title')?.trim() || DEFAULT_TITLE,
    embedded: q.get('embed') === '1',
    hostOrigin: host && new URL(host).origin,
  }
}
