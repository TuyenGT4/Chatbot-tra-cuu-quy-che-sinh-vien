import { SendHorizontal, Square } from 'lucide-react'
import { useState, type FormEvent, type KeyboardEvent, type Ref } from 'react'
import styles from './Composer.module.css'

const MAX_CHARS = 1000 // khớp CHAT_MAX_CHARS mặc định của API
const COUNTER_FROM = 800

interface Props {
  ref: Ref<HTMLTextAreaElement>
  streaming: boolean
  disabled: boolean
  onSend: (question: string) => void
  onStop: () => void
}

export function Composer({ ref, streaming, disabled, onSend, onStop }: Props) {
  const [text, setText] = useState('')
  const canSend = !disabled && !streaming && text.trim() !== ''

  const submit = (ev?: FormEvent) => {
    ev?.preventDefault()
    if (!canSend) return
    onSend(text)
    setText('')
  }
  const onKeyDown = (ev: KeyboardEvent) => {
    // isComposing: Enter đang chốt chữ của bộ gõ tiếng Việt, không phải gửi
    if (ev.key === 'Enter' && !ev.shiftKey && !ev.nativeEvent.isComposing) {
      ev.preventDefault()
      submit()
    }
  }

  return (
    <form className={styles.form} onSubmit={submit}>
      <div className={styles.row}>
        <textarea
          ref={ref} rows={1} value={text} maxLength={MAX_CHARS} disabled={disabled}
          placeholder="Nhập câu hỏi về quy chế…" aria-label="Câu hỏi"
          onChange={(ev) => setText(ev.target.value)} onKeyDown={onKeyDown}
        />
        {streaming ? (
          <button key="stop" type="button" onClick={onStop} title="Dừng" aria-label="Dừng trả lời"><Square size={16} fill="currentColor" aria-hidden /></button>
        ) : (
          <button key="send" type="submit" disabled={!canSend} title="Gửi" aria-label="Gửi câu hỏi"><SendHorizontal size={18} aria-hidden /></button>
        )}
      </div>
      <p>
        {text.length >= COUNTER_FROM
          ? `${text.length}/${MAX_CHARS} ký tự`
          : 'Câu trả lời tự động, hãy đối chiếu văn bản gốc.'}
      </p>
    </form>
  )
}
