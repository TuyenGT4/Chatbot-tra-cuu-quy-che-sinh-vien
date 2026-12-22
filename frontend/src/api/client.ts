import { SSEParser, type RawSSEEvent } from './sse'
import type { ChatEvent, SessionDetail } from './types'

const IDLE_TIMEOUT_MS = 120_000 // như READ_TIMEOUT_S của api_client.py: chờ LLM dự phòng có thể lâu
const REQUEST_TIMEOUT_MS = 15_000

const CONNECT_ERROR = 'Không kết nối được máy chủ tra cứu. Vui lòng kiểm tra mạng rồi thử lại.'
const TIMEOUT_ERROR = 'Máy chủ phản hồi quá lâu, vui lòng thử lại.'
const GENERIC_ERROR = 'Yêu cầu không thành công, vui lòng thử lại sau.'
const BAD_STREAM_ERROR = 'Kết nối bị ngắt trước khi nhận đủ câu trả lời, vui lòng thử lại.'

/** Lỗi gọi API; `message` là câu hiển thị được cho người dùng. */
export class ApiError extends Error {
  readonly status: number | null
  readonly retryAfterS: number | null

  constructor(message: string, status: number | null = null, retryAfterS: number | null = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.retryAfterS = retryAfterS
  }
}

/** `detail` của FastAPI là chuỗi (404/409/429) hoặc danh sách lỗi kiểm tra dữ liệu (422). */
async function toApiError(resp: Response): Promise<ApiError> {
  let message = GENERIC_ERROR
  try {
    const { detail } = (await resp.json()) as { detail?: unknown }
    if (typeof detail === 'string' && detail) message = detail
    else if (Array.isArray(detail) && typeof detail[0]?.msg === 'string') {
      message = detail[0].msg.replace(/^Value error, /, '') || GENERIC_ERROR
    }
  } catch {
    // thân phản hồi không phải JSON (ví dụ lỗi từ proxy): dùng câu chung
  }
  const retryAfter = Number(resp.headers.get('Retry-After'))
  return new ApiError(message, resp.status, retryAfter > 0 ? retryAfter : null)
}

function get(url: string, signal: AbortSignal): Promise<Response> {
  return fetch(url, { signal: AbortSignal.any([signal, AbortSignal.timeout(REQUEST_TIMEOUT_MS)]) })
}

export async function isHealthy(apiBase: string, signal: AbortSignal): Promise<boolean> {
  try {
    return (await get(`${apiBase}/health`, signal)).ok
  } catch {
    return false
  }
}

/** Lịch sử phiên; `null` nếu phiên không còn (404) hoặc mã phiên hỏng (422). */
export async function getSession(apiBase: string, id: string, signal: AbortSignal): Promise<SessionDetail | null> {
  let resp: Response
  try {
    resp = await get(`${apiBase}/api/sessions/${encodeURIComponent(id)}`, signal)
  } catch (err) {
    if (signal.aborted) throw err
    throw new ApiError(CONNECT_ERROR)
  }
  if (resp.status === 404 || resp.status === 422) return null
  if (!resp.ok) throw await toApiError(resp)
  return (await resp.json()) as SessionDetail
}

function decode(raw: RawSSEEvent): ChatEvent {
  return { event: raw.event, data: JSON.parse(raw.data) } as ChatEvent
}

/**
 * Gửi câu hỏi và phát từng sự kiện. Lỗi HTTP, mạng, quá hạn hoặc luồng đứt giữa chừng đều thành `ApiError`;
 * khi `signal` bị hủy (nút dừng) thì ném lỗi gốc để nơi gọi tự phân biệt.
 */
export async function* streamChat(
  apiBase: string,
  message: string,
  sessionId: string | null,
  signal: AbortSignal,
): AsyncGenerator<ChatEvent> {
  const idle = new AbortController()
  let timer = setTimeout(() => idle.abort(), IDLE_TIMEOUT_MS)
  const keepAlive = () => {
    clearTimeout(timer)
    timer = setTimeout(() => idle.abort(), IDLE_TIMEOUT_MS)
  }
  try {
    const resp = await fetch(`${apiBase}/api/chat`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(sessionId ? { message, session_id: sessionId } : { message }),
      signal: AbortSignal.any([signal, idle.signal]),
    })
    if (!resp.ok) throw await toApiError(resp)
    if (!resp.body) throw new ApiError(BAD_STREAM_ERROR)

    const reader = resp.body.getReader()
    const decoder = new TextDecoder()
    const parser = new SSEParser()
    for (;;) {
      const { done, value } = await reader.read()
      keepAlive()
      const raw = done ? [...parser.push(decoder.decode()), ...parser.end()] : parser.push(decoder.decode(value, { stream: true }))
      for (const ev of raw.map(decode)) {
        yield ev
        if (ev.event === 'done' || ev.event === 'error') return
      }
      if (done) throw new ApiError(BAD_STREAM_ERROR)
    }
  } catch (err) {
    if (signal.aborted || err instanceof ApiError) throw err
    if (idle.signal.aborted) throw new ApiError(TIMEOUT_ERROR)
    throw new ApiError(err instanceof SyntaxError ? BAD_STREAM_ERROR : CONNECT_ERROR)
  } finally {
    clearTimeout(timer)
  }
}
