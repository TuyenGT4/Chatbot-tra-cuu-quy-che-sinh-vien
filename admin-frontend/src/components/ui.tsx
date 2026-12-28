import { X } from 'lucide-react'
import { useEffect, useId, useRef, type ReactNode } from 'react'
import type { Status } from '../api/types'
import { STATUS_LABELS, WARNING_LABELS, fmtScore } from '../lib/format'
import css from './ui.module.css'

export function StatusPill({ status }: { status: Status | null }) {
  if (!status) return <span className={css.pill}>Không rõ</span>
  return <span className={`${css.pill} ${css[status]}`}>{STATUS_LABELS[status]}</span>
}

export type Tone = 'info' | 'error' | 'unverified' | 'refused_threshold' | 'answered' | 'fallback'
export function Tag({ tone, children, title }: { tone?: Tone; children: ReactNode; title?: string }) {
  return <span className={`${css.pill} ${tone ? css[tone] : ''}`} title={title}>{children}</span>
}

export function WarningTag({ code }: { code: string }) {
  return <Tag tone={code === 'other' ? undefined : 'unverified'}>{WARNING_LABELS[code] ?? code}</Tag>
}

export function Notice({ tone, onRetry, children }: { tone?: 'bad' | 'warn'; onRetry?: () => void; children: ReactNode }) {
  return (
    <div className={`${css.notice} ${tone ? css[tone] : ''}`} role={tone === 'bad' ? 'alert' : 'status'}>
      {children}
      {onRetry && <button type="button" onClick={onRetry}>Thử lại</button>}
    </div>
  )
}

export function Panel({ title, aside, children, flush }: { title: string; aside?: ReactNode; children: ReactNode; flush?: boolean }) {
  return (
    <section className={css.panel}>
      <header><h2>{title}</h2>{aside}</header>
      <div className={flush ? undefined : css.panelBody}>{children}</div>
    </section>
  )
}

export function Segmented<T extends string | number>({ label, value, options, onChange }: {
  label: string; value: T; options: { value: T; label: string }[]; onChange: (v: T) => void
}) {
  return (
    <div className={css.segmented} role="group" aria-label={label}>
      {options.map((o) => (
        <button key={o.value} type="button" aria-pressed={o.value === value} onClick={() => onChange(o.value)}>{o.label}</button>
      ))}
    </div>
  )
}

/** Thanh điểm dense 0–1 với vạch ngưỡng; dưới ngưỡng thì thanh màu xám. */
export function ScoreBar({ score, threshold }: { score: number | null; threshold: number }) {
  if (score === null) return <span className="mono muted">không lưu điểm</span>
  const pct = Math.min(1, Math.max(0, score)) * 100
  const passed = score >= threshold
  return (
    <div className={css.score} role="img"
      aria-label={`Điểm dense ${fmtScore(score)}, ${passed ? 'đạt' : 'dưới'} ngưỡng ${threshold.toFixed(2)}`}>
      <div className={css.track}>
        <div className={`${css.fill} ${passed ? '' : css.below}`} style={{ width: `${pct}%` }} />
        <div className={css.tick} style={{ left: `${threshold * 100}%` }} />
      </div>
      <span className="mono">{fmtScore(score)}</span>
    </div>
  )
}

/** <dialog> gốc của trình duyệt: tự giữ tiêu điểm bên trong, đóng bằng Esc và trả tiêu điểm về nút đã mở. */
function useDialog(onClose: () => void, locked = false) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const el = ref.current
    if (el && !el.open) el.showModal()
    return () => el?.close()
  }, [])
  return {
    ref,
    onCancel: (e: React.SyntheticEvent) => {
      e.preventDefault()
      if (!locked) onClose()
    },
    onKeyDown: (e: React.KeyboardEvent) => {
      if (e.key !== 'Escape') return
      e.preventDefault() // chặn cả lần Esc thứ hai: trình duyệt có thể đóng dialog mà không hỏi
      if (!locked) onClose()
    },
    onMouseDown: (e: React.MouseEvent) => {
      if (!locked && e.target === e.currentTarget) onClose() // bấm ra nền
    },
  }
}

/** Modal mở từ Drawer phải đặt cạnh, không đặt bên trong: sự kiện Esc nổi bọt sẽ đóng luôn Drawer. */
export function Drawer({ title, actions, footer, wide, onClose, children }: {
  title: string; actions?: ReactNode; footer?: ReactNode; wide?: boolean; onClose: () => void; children: ReactNode
}) {
  const id = useId()
  return (
    <dialog {...useDialog(onClose)} className={`${css.dialog} ${css.drawer} ${wide ? css.wide : ''}`} aria-labelledby={id}>
      <header>
        <h2 id={id}>{title}</h2>
        {actions}
        <button type="button" className={`${css.button} ${css.icon}`} onClick={onClose} aria-label="Đóng"><X size={16} /></button>
      </header>
      <div className={css.drawerBody}>{children}</div>
      {footer && <div className={css.modalFoot}>{footer}</div>}
    </dialog>
  )
}

export function ConfirmModal({ title, confirmLabel, danger, busy, busyLabel = 'Đang xử lý…', disabled, wide, error, onConfirm, onClose, children }: {
  title: string; confirmLabel: string; danger?: boolean; busy: boolean; busyLabel?: string; disabled?: boolean; wide?: boolean; error: string | null
  onConfirm: () => void; onClose: () => void; children: ReactNode
}) {
  const id = useId()
  return (
    <dialog {...useDialog(onClose, busy)} className={`${css.dialog} ${css.modal} ${wide ? css.wideModal : ''}`} aria-labelledby={id}>
      <div className={css.modalBody}>
        <h2 id={id}>{title}</h2>
        {children}
        {error && <Notice tone="bad">{error}</Notice>}
      </div>
      <div className={css.modalFoot}>
        <button type="button" className={css.button} onClick={onClose} disabled={busy} autoFocus>Hủy</button>
        <button type="button" className={`${css.button} ${danger ? css.danger : css.primary}`} onClick={onConfirm} disabled={busy || disabled}>
          {busy ? busyLabel : confirmLabel}
        </button>
      </div>
    </dialog>
  )
}
