import { useCallback, useEffect, useRef, useState } from 'react'
import { isHealthy } from './api/client'
import styles from './App.module.css'
import { Composer } from './components/Composer'
import { Header } from './components/Header'
import { MessageList } from './components/MessageList'
import { Suggestions } from './components/Suggestions'
import { useChat } from './hooks/useChat'
import { onHostOpen, postToHost } from './lib/bridge'
import type { WidgetConfig } from './lib/config'

export function App({ config }: { config: WidgetConfig }) {
  const chat = useChat(config.apiBase)
  const [online, setOnline] = useState<boolean | null>(null)
  const inputRef = useRef<HTMLTextAreaElement>(null)
  const close = useCallback(() => postToHost(config, 'close'), [config])

  useEffect(() => {
    document.title = config.title
    const ctrl = new AbortController()
    void isHealthy(config.apiBase, ctrl.signal).then((ok) => {
      if (!ctrl.signal.aborted) setOnline(ok)
    })
    return () => ctrl.abort()
  }, [config])

  useEffect(() => {
    const off = onHostOpen(config, () => {
      // Màn hình cảm ứng: không tự focus, tránh bàn phím ảo bật lên che câu hỏi gợi ý
      if (window.matchMedia('(pointer: fine)').matches) inputRef.current?.focus()
    })
    postToHost(config, 'ready')
    return off
  }, [config])

  useEffect(() => {
    if (!config.embedded) return
    const onKey = (ev: KeyboardEvent) => ev.key === 'Escape' && close()
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [config, close])

  const startNew = () => {
    chat.newChat()
    inputRef.current?.focus()
  }

  return (
    <div className={styles.app}>
      <Header title={config.title} online={online} onNewChat={startNew} onClose={config.embedded ? close : undefined} />
      {chat.phase === 'restoring' && <p className={styles.center} role="status">Đang tải lại cuộc trò chuyện…</p>}
      {chat.phase === 'restore_failed' && (
        <div className={styles.center} role="alert">
          <p>Chưa tải lại được cuộc trò chuyện trước đó.</p>
          <button className={styles.action} onClick={() => void chat.restore()}>Thử lại</button>
          <button className={styles.action} onClick={startNew}>Cuộc trò chuyện mới</button>
        </div>
      )}
      {(chat.phase === 'idle' || chat.phase === 'streaming') &&
        (chat.items.length ? (
          <MessageList items={chat.items} canRetry={chat.phase === 'idle' && !chat.full} onRetry={chat.retryLast} />
        ) : (
          <Suggestions onPick={(q) => void chat.send(q)} />
        ))}
      {chat.full && (
        <div className={styles.full} role="alert">
          <p>Cuộc trò chuyện đã đạt giới hạn 200 tin nhắn.</p>
          <button className={styles.action} onClick={startNew}>Cuộc trò chuyện mới</button>
        </div>
      )}
      <Composer
        ref={inputRef}
        streaming={chat.phase === 'streaming'}
        disabled={chat.full || chat.phase === 'restoring' || chat.phase === 'restore_failed'}
        onSend={(q) => void chat.send(q)}
        onStop={chat.stop}
      />
    </div>
  )
}
