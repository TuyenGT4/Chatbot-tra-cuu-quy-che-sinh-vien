import { afterEach, expect, test, vi } from 'vitest'
import { ApiError, getSession, streamChat } from './client'
import { SSEParser } from './sse'
import type { ChatEvent } from './types'

const API = 'http://api.test'
const signal = () => new AbortController().signal

function streamOf(...chunks: Uint8Array[]): Response {
  return new Response(new ReadableStream({
    start(c) {
      chunks.forEach((x) => c.enqueue(x))
      c.close()
    },
  }))
}
async function collect(sessionId: string | null = null): Promise<ChatEvent[]> {
  const out: ChatEvent[] = []
  for await (const ev of streamChat(API, '[MOCK] hỏi', sessionId, signal())) out.push(ev)
  return out
}
const json = (body: unknown, status: number, headers = {}) => new Response(JSON.stringify(body), { status, headers })

afterEach(() => vi.unstubAllGlobals())

test('parser ghép sự kiện bị cắt ở mọi vị trí, bỏ chú thích và chấp nhận CRLF', () => {
  const text = ': ping\r\nevent: delta\r\ndata: {"text":"a"}\r\n\r\nevent: done\ndata: {}\n\n'
  for (let i = 0; i <= text.length; i++) {
    const p = new SSEParser()
    expect([...p.push(text.slice(0, i)), ...p.push(text.slice(i)), ...p.end()]).toEqual([
      { event: 'delta', data: '{"text":"a"}' }, { event: 'done', data: '{}' },
    ])
  }
})

test('ký tự tiếng Việt bị cắt giữa byte vẫn đúng', async () => {
  const bytes = new TextEncoder().encode('event: delta\ndata: {"text":"Điều kiện"}\n\nevent: done\ndata: {}\n\n')
  vi.stubGlobal('fetch', async () => streamOf(...Array.from(bytes, (b) => Uint8Array.of(b))))
  const events = await collect()
  expect(events[0]).toEqual({ event: 'delta', data: { text: 'Điều kiện' } })
  expect(events[1].event).toBe('done')
})

test('chỉ gửi session_id khi đã có phiên', async () => {
  const bodies: unknown[] = []
  vi.stubGlobal('fetch', async (_url: string, init: RequestInit) => {
    bodies.push(JSON.parse(String(init.body)))
    return streamOf(new TextEncoder().encode('event: done\ndata: {}\n\n'))
  })
  await collect()
  await collect('s1')
  expect(bodies).toEqual([{ message: '[MOCK] hỏi' }, { message: '[MOCK] hỏi', session_id: 's1' }])
})

test('luồng đứt trước done thành ApiError', async () => {
  vi.stubGlobal('fetch', async () => streamOf(new TextEncoder().encode('event: delta\ndata: {"text":"a"}\n\n')))
  await expect(collect()).rejects.toThrow('Kết nối bị ngắt')
})

test('409, 429 và 422 giữ thông báo của API', async () => {
  vi.stubGlobal('fetch', async () => json({ detail: '[MOCK] đầy' }, 409))
  await expect(collect()).rejects.toMatchObject({ status: 409, message: '[MOCK] đầy' })
  vi.stubGlobal('fetch', async () => json({ detail: '[MOCK] nhanh' }, 429, { 'Retry-After': '60' }))
  await expect(collect()).rejects.toMatchObject({ status: 429, retryAfterS: 60 })
  vi.stubGlobal('fetch', async () => json({ detail: [{ msg: 'Value error, [MOCK] trống' }] }, 422))
  await expect(collect()).rejects.toMatchObject({ message: '[MOCK] trống' })
})

test('getSession: 404 và 422 trả null, lỗi mạng ném ApiError', async () => {
  for (const status of [404, 422]) {
    vi.stubGlobal('fetch', async () => json({ detail: 'x' }, status))
    expect(await getSession(API, 'x', signal())).toBeNull()
  }
  vi.stubGlobal('fetch', async () => { throw new TypeError('network') })
  await expect(getSession(API, 'x', signal())).rejects.toBeInstanceOf(ApiError)
})
