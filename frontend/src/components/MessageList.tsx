import { useEffect, useRef } from 'react'
import type { ChatItem } from '../hooks/useChat'
import { Answer } from './Answer'
import styles from './MessageList.module.css'

interface Props {
  items: ChatItem[]
  canRetry: boolean
  onRetry: () => void
}

const STICK_PX = 80

export function MessageList({ items, canRetry, onRetry }: Props) {
  const box = useRef<HTMLDivElement>(null)
  const stick = useRef(true) // người dùng cuộn lên đọc lại thì không kéo xuống theo chữ đang stream

  const count = items.length
  useEffect(() => {
    stick.current = true
  }, [count])
  useEffect(() => {
    if (stick.current && box.current) box.current.scrollTop = box.current.scrollHeight
  }, [items])

  const onScroll = () => {
    const el = box.current
    if (el) stick.current = el.scrollHeight - el.scrollTop - el.clientHeight < STICK_PX
  }

  return (
    <div ref={box} className={styles.list} onScroll={onScroll} tabIndex={0} role="log" aria-label="Nội dung trò chuyện">
      <div className={styles.inner}>
        {items.map((it, i) =>
          it.role === 'user' ? (
            <div key={it.id} className={styles.user}>{it.text}</div>
          ) : (
            <Answer key={it.id} turn={it.turn} onRetry={canRetry && i === items.length - 1 ? onRetry : undefined} />
          ),
        )}
      </div>
    </div>
  )
}
