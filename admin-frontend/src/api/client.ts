import { justBelow } from '../lib/drilldown'
import type {
  AdminDocument, Days, Health, LogQuery, LogRow, Overview, PlaygroundRequest, PlaygroundResult, ReindexReport, Trace,
} from './types'

const TOKEN_KEY = 'epu-rag-ops-token'
const READ_TIMEOUT_MS = 15_000
const SLOW_TIMEOUT_MS = 90_000 // dựng lại BM25 hoặc nhúng câu hỏi trên CPU có thể mất nhiều giây
export const PAGE_SIZE = 50

const CONNECT_ERROR = 'Không kết nối được API. Kiểm tra máy chủ và ADMIN_API_TARGET rồi thử lại.'
const TIMEOUT_ERROR = 'API phản hồi quá lâu, vui lòng thử lại.'
const GENERIC_ERROR = 'Yêu cầu không thành công, vui lòng thử lại.'
export const EXPIRED_MESSAGE = 'Phiên đăng nhập đã hết hạn, vui lòng đăng nhập lại.'

/** Lỗi gọi API; `message` là câu hiển thị được cho người dùng. */
export class ApiError extends Error {
  readonly status: number | null
  constructor(message: string, status: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}

// sessionStorage: token mất khi đóng tab, không dùng chung giữa các tab như localStorage
export const getToken = (): string | null => sessionStorage.getItem(TOKEN_KEY)
export const clearToken = (): void => sessionStorage.removeItem(TOKEN_KEY)

let onUnauthorized: () => void = () => {}
/** Ứng dụng đăng ký việc cần làm khi token hết hạn (về trang đăng nhập). */
export function setUnauthorizedHandler(handler: () => void): void {
  onUnauthorized = handler
}

interface Options {
  method?: 'GET' | 'POST' | 'PATCH'
  body?: unknown
  signal?: AbortSignal
  timeoutMs?: number
  auth?: boolean
}

async function errorMessage(resp: Response): Promise<string> {
  try {
    const { detail } = (await resp.json()) as { detail?: unknown }
    if (typeof detail === 'string' && detail) return detail
    if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
      return detail[0].msg.replace(/^Value error, /, '') || GENERIC_ERROR
    }
  } catch {
    // thân phản hồi không phải JSON (ví dụ proxy không nối được API): dùng câu chung
  }
  return resp.status >= 500 ? CONNECT_ERROR : GENERIC_ERROR
}

async function request(path: string, options: Options = {}): Promise<Response> {
  const { method = 'GET', body, signal, timeoutMs = READ_TIMEOUT_MS, auth = true } = options
  const headers: Record<string, string> = {}
  const token = auth ? getToken() : null
  if (token) headers.Authorization = `Bearer ${token}`
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  const timeout = AbortSignal.timeout(timeoutMs)
  let resp: Response
  try {
    resp = await fetch(path, {
      method, headers,
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: signal ? AbortSignal.any([signal, timeout]) : timeout,
    })
  } catch (err) {
    if (signal?.aborted) throw err
    throw new ApiError(timeout.aborted ? TIMEOUT_ERROR : CONNECT_ERROR)
  }
  if (resp.ok) return resp
  if (resp.status === 401 && auth) {
    // Phản hồi muộn của token cũ không được xóa phiên vừa đăng nhập lại
    if (getToken() === token) {
      clearToken()
      onUnauthorized()
    }
    throw new ApiError(EXPIRED_MESSAGE, 401)
  }
  if (resp.status === 429) {
    const wait = Number(resp.headers.get('Retry-After')) || 60
    throw new ApiError(`Quá nhiều yêu cầu. Thử lại sau khoảng ${wait} giây.`, 429)
  }
  throw new ApiError(await errorMessage(resp), resp.status)
}

const json = async <T>(path: string, options?: Options): Promise<T> => (await request(path, options)).json() as Promise<T>

export async function login(username: string, password: string): Promise<void> {
  try {
    const data = await json<{ access_token: string }>('/api/admin/login', {
      method: 'POST', body: { username, password }, auth: false,
    })
    sessionStorage.setItem(TOKEN_KEY, data.access_token)
  } catch (err) {
    if (err instanceof ApiError && err.status === 429) {
      throw new ApiError(`Đã đăng nhập quá 5 lần trong một phút. ${err.message.replace('Quá nhiều yêu cầu. ', '')}`, 429)
    }
    throw err
  }
}

export function logParams(q: LogQuery): URLSearchParams {
  const p = new URLSearchParams({ limit: String(PAGE_SIZE), offset: String(q.offset) })
  for (const status of q.statuses) p.append('status', status)
  const maxScore = q.maxScore && q.maxExclusive ? String(justBelow(Number(q.maxScore))) : q.maxScore
  const optional = {
    search: q.search.trim(), provider: q.provider, has_warning: q.warning,
    min_score: q.minScore, max_score: maxScore, date_from: q.dateFrom, date_to: q.dateTo,
  }
  for (const [key, value] of Object.entries(optional)) if (value) p.set(key, value)
  return p
}

export async function getLogs(query: LogQuery, signal?: AbortSignal): Promise<{ rows: LogRow[]; total: number }> {
  const resp = await request(`/api/admin/logs?${logParams(query)}`, { signal })
  const rows = (await resp.json()) as LogRow[]
  const header = resp.headers.get('X-Total-Count')
  return { rows, total: header === null ? query.offset + rows.length : Number(header) }
}

export const getOverview = (days: Days, signal?: AbortSignal) => json<Overview>(`/api/admin/overview?days=${days}`, { signal })
export const getTrace = (id: number, signal?: AbortSignal) => json<Trace>(`/api/admin/logs/${id}`, { signal })
export const getDocuments = (signal?: AbortSignal) => json<AdminDocument[]>('/api/admin/documents', { signal })

export const setDocumentActive = (docId: string, isActive: boolean) =>
  json<ReindexReport>(`/api/admin/documents/${encodeURIComponent(docId)}`, {
    method: 'PATCH', body: { is_active: isActive }, timeoutMs: SLOW_TIMEOUT_MS,
  })
export const reindex = () => json<ReindexReport>('/api/admin/reindex', { method: 'POST', timeoutMs: SLOW_TIMEOUT_MS })
export const retrieve = (body: PlaygroundRequest, signal?: AbortSignal) =>
  json<PlaygroundResult>('/api/admin/playground/retrieve', { method: 'POST', body, signal, timeoutMs: SLOW_TIMEOUT_MS })

/** `null` khi không gọi được API. API trả 503 kèm thân JSON khi mất kết nối DB. */
export async function getHealth(signal?: AbortSignal): Promise<Health | null> {
  try {
    const timeout = AbortSignal.timeout(READ_TIMEOUT_MS)
    const resp = await fetch('/health', { signal: signal ? AbortSignal.any([signal, timeout]) : timeout })
    return (await resp.json()) as Health
  } catch {
    return null
  }
}
