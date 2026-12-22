import { useCallback, useEffect, useRef, useState } from 'react'
import { ApiError, getSession, streamChat } from '../api/client'
import type { HistoryMessage } from '../api/types'
import { loadSessionId, saveSessionId } from '../lib/storage'
import { applyEvent, EMPTY_TURN, failedTurn, turnFromHistory, type Turn } from '../lib/turn'

const MAX_SESSION_MESSAGES = 200 // khớp MAX_SESSION_MESSAGES của API

export type ChatItem =
  | { id: string; role: 'user'; text: string }
  | { id: string; role: 'assistant'; turn: Turn }

export type Phase = 'restoring' | 'restore_failed' | 'idle' | 'streaming'

function fromHistory(m: HistoryMessage): ChatItem {
  const id = `h${m.id}`
  return m.role === 'user' ? { id, role: 'user', text: m.content } : { id, role: 'assistant', turn: turnFromHistory(m) }
}

function errorText(err: unknown): string {
  if (!(err instanceof ApiError)) return ''
  return err.status === 429 && err.retryAfterS ? `${err.message} (khoảng ${err.retryAfterS} giây)` : err.message
}

export function useChat(apiBase: string) {
  const [items, setItems] = useState<ChatItem[]>([])
  const [phase, setPhase] = useState<Phase>(() => (loadSessionId() ? 'restoring' : 'idle'))
  const [full, setFull] = useState(false)
  const session = useRef<string | null>(loadSessionId())
  const active = useRef<AbortController | null>(null) // khác null = đang nạp lịch sử hoặc đang stream
  const counter = useRef(0)

  const setSession = useCallback((id: string | null) => {
    session.current = id
    saveSessionId(id)
  }, [])

  const restore = useCallback(async () => {
    const id = session.current
    if (!id) return
    active.current?.abort()
    const ctrl = new AbortController()
    active.current = ctrl
    setPhase('restoring')
    try {
      const detail = await getSession(apiBase, id, ctrl.signal)
      if (ctrl.signal.aborted) return
      if (detail) {
        setItems(detail.messages.map(fromHistory))
        setFull(detail.messages.length >= MAX_SESSION_MESSAGES)
      } else {
        setSession(null) // phiên không còn: bắt đầu sạch, API tạo phiên mới ở câu hỏi đầu tiên
      }
      setPhase('idle')
    } catch {
      // Lỗi mạng tạm thời: giữ mã phiên để người dùng thử lại, không xóa mất hội thoại
      if (!ctrl.signal.aborted) setPhase('restore_failed')
    } finally {
      if (active.current === ctrl) active.current = null
    }
  }, [apiBase, setSession])

  useEffect(() => {
    void restore()
    return () => {
      active.current?.abort()
      active.current = null
    }
  }, [restore])

  const send = useCallback(async (question: string) => {
    const text = question.trim()
    if (!text || active.current) return // chống gửi trùng khi đang stream
    const ctrl = new AbortController()
    active.current = ctrl
    const n = ++counter.current
    const answerId = `a${n}`
    let turn = EMPTY_TURN
    const show = (next: Turn) => {
      turn = next
      setItems((prev) => prev.map((it) => (it.id === answerId ? { id: answerId, role: 'assistant', turn: next } : it)))
    }
    const pair: ChatItem[] = [{ id: `q${n}`, role: 'user', text }, { id: answerId, role: 'assistant', turn }]
    setItems((prev) => [...prev, ...pair])
    setPhase('streaming')

    const run = async () => {
      for await (const ev of streamChat(apiBase, text, session.current, ctrl.signal)) {
        if (ctrl.signal.aborted) return
        if (ev.event === 'meta') setSession(ev.data.session_id)
        show(applyEvent(turn, ev))
      }
    }
    try {
      try {
        await run()
      } catch (err) {
        if (!(err instanceof ApiError && err.status === 404 && session.current)) throw err
        setSession(null) // phiên bị xóa phía máy chủ: hỏi lại một lần trong phiên mới
        setItems(pair)
        await run()
      }
    } catch (err) {
      if (!ctrl.signal.aborted) {
        if (err instanceof ApiError && err.status === 409) setFull(true)
        show(failedTurn(errorText(err)))
      }
    } finally {
      if (ctrl.signal.aborted && !turn.finished) show({ ...turn, finished: true, status: 'stopped' })
      if (active.current === ctrl) {
        active.current = null
        setPhase('idle')
      }
    }
  }, [apiBase, setSession])

  const stop = useCallback(() => active.current?.abort(), [])

  /** Hỏi lại câu cuối bị lỗi: bỏ cặp hỏi–đáp lỗi rồi gửi lại. */
  const retryLast = useCallback(() => {
    const last = items.at(-2)
    if (active.current || last?.role !== 'user') return
    setItems(items.slice(0, -2))
    void send(last.text)
  }, [items, send])

  const newChat = useCallback(() => {
    active.current?.abort()
    active.current = null
    setSession(null)
    setItems([])
    setFull(false)
    setPhase('idle')
  }, [setSession])

  return { items, phase, full, send, stop, retryLast, newChat, restore }
}
