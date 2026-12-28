import { useState } from 'react'
import { ApiError, getSessionStats, previewCleanup, runCleanup } from '../../api/client'
import type { CleanupResult } from '../../api/types'
import { ConfirmModal, Notice, Panel } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { fmtDateTime, fmtInt } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import css from './Ops.module.css'

const MIN_DAYS = 7
const MAX_DAYS = 3650
const message = (err: unknown) => (err instanceof Error ? err.message : String(err))

/** Chỉ mở nút xóa sau khi chạy thử với đúng số ngày đang chọn; đổi số ngày thì phải chạy thử lại. */
export function SessionCleanup() {
  const { data: stats, error, reload } = useQuery('session-stats', getSessionStats)
  const [days, setDays] = useState('90')
  const [preview, setPreview] = useState<CleanupResult | null>(null)
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const [done, setDone] = useState<CleanupResult | null>(null)
  const count = Number(days)
  const valid = Number.isInteger(count) && count >= MIN_DAYS && count <= MAX_DAYS

  async function dryRun() {
    setBusy(true)
    setFailure(null)
    setDone(null)
    try {
      setPreview(await previewCleanup(count))
    } catch (err) {
      setFailure(message(err))
    } finally {
      setBusy(false)
    }
  }

  async function remove() {
    if (!preview) return
    setBusy(true)
    setFailure(null)
    try {
      setDone(await runCleanup(preview.older_than_days, preview.sessions))
    } catch (err) {
      setFailure(err instanceof ApiError && err.status === null ? `${err.message} Có thể máy chủ đã xóa xong, hãy xem lại số liệu và Audit Log.` : message(err))
    } finally {
      // Dù thành công hay lỗi, kết quả chạy thử cũ không còn đáng tin
      setPreview(null)
      setConfirming(false)
      setBusy(false)
      reload()
    }
  }

  const facts: [string, string][] = stats ? [
    ['Tổng số phiên', fmtInt(stats.total_sessions)], ['Tổng số tin nhắn', fmtInt(stats.total_messages)],
    ['Phiên không hoạt động quá 30 ngày', fmtInt(stats.older_than_30_days)], ['Phiên không hoạt động quá 90 ngày', fmtInt(stats.older_than_90_days)],
    [`Phiên gần giới hạn (từ ${stats.near_limit_from}/${stats.message_limit} tin)`, fmtInt(stats.near_limit)],
    ['Hoạt động cũ nhất', fmtDateTime(stats.oldest_active_at)],
  ] : []

  return (
    <div className={css.stack}>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      <Panel title="Phiên chat hiện có"><dl className={css.stats}>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}</dl></Panel>
      <Panel title="Xóa phiên cũ">
        <div className={css.stack}>
          <div className={css.filters}>
            <label className={css.days}>Không hoạt động quá
              <input className={`${ui.input} mono`} type="number" min={MIN_DAYS} max={MAX_DAYS} value={days} disabled={busy} aria-label="Số ngày"
                onChange={(e) => { setDays(e.target.value); setPreview(null); setDone(null) }} />ngày</label>
            <button type="button" className={ui.button} disabled={!valid || busy} onClick={dryRun}>Chạy thử</button>
            <GuardedButton need="super_admin" className={`${ui.button} ${ui.danger}`} disabled={!preview || preview.sessions === 0 || busy} onClick={() => setConfirming(true)}>
              {preview?.sessions ? `Xóa ${fmtInt(preview.sessions)} phiên` : 'Xóa phiên'}</GuardedButton>
          </div>
          {!valid && <p className="muted">Số ngày từ {MIN_DAYS} đến {MAX_DAYS}.</p>}
          {preview && (
            <Notice>{preview.sessions === 0 ? `Không có phiên nào không hoạt động quá ${preview.older_than_days} ngày.`
              : `Chạy thử: sẽ xóa ${fmtInt(preview.sessions)} phiên và ${fmtInt(preview.messages)} tin nhắn. Chưa xóa gì.`}</Notice>
          )}
          {done && <Notice>Đã xóa {fmtInt(done.sessions)} phiên và {fmtInt(done.messages)} tin nhắn.</Notice>}
          {failure && <Notice tone="bad">{failure}</Notice>}
        </div>
      </Panel>
      {confirming && preview && (
        <ConfirmModal title={`Xóa ${fmtInt(preview.sessions)} phiên chat?`} confirmLabel="Xóa vĩnh viễn" danger busy={busy} error={null}
          onConfirm={remove} onClose={() => setConfirming(false)}>
          <p>Xóa vĩnh viễn {fmtInt(preview.sessions)} phiên và {fmtInt(preview.messages)} tin nhắn không hoạt động quá {preview.older_than_days} ngày. Không thể hoàn tác.</p>
          <Notice tone="warn">Nhật ký, trace và số liệu Tổng quan của các lượt này cũng mất. Nên sao lưu bằng scripts/db_backup.sh trước.</Notice>
        </ConfirmModal>
      )}
    </div>
  )
}
