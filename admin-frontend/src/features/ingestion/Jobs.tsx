import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { JOB_PAGE_SIZE, cancelJob, getJob, getJobs } from '../../api/client'
import type { Job, JobStatus } from '../../api/types'
import { ConfirmModal, Notice, Tag, type Tone } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { JOB_LABELS, NONE, fmtDateTime, fmtInt } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import { navigate } from '../../lib/route'
import css from './Ingestion.module.css'

const POLL_MS = 1500
const TONES: Record<JobStatus, Tone | undefined> = { queued: undefined, running: 'info', succeeded: 'answered', failed: 'error', cancelled: 'refused_threshold' }
const isOpen = (job: Job): boolean => job.status === 'queued' || job.status === 'running'
const num = (job: Job, key: string): string => {
  const value = job.result?.[key]
  return typeof value === 'number' ? fmtInt(value) : NONE
}

export function JobView({ id, onDone, onLeave }: { id: string; onDone: () => void; onLeave: () => void }) {
  const { data: job, error, loading, reload } = useQuery(id, (signal) => getJob(id, signal))
  const [confirming, setConfirming] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const open = job !== null && isOpen(job)

  // Hẹn lần hỏi kế tiếp sau khi lần trước trả lời, kể cả khi lần đó lỗi mạng
  useEffect(() => {
    if (!open || loading) return
    const timer = setTimeout(reload, POLL_MS)
    return () => clearTimeout(timer)
  }, [open, loading, job, error, reload])

  const wasOpen = useRef(false)
  useEffect(() => {
    if (wasOpen.current && job?.status === 'succeeded') onDone()
    wasOpen.current = open
  }, [open, job, onDone])

  async function cancel() {
    setBusy(true)
    setFailure(null)
    try {
      await cancelJob(id)
      setConfirming(false)
    } catch (err) {
      setFailure(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
      reload()
    }
  }

  if (!job) return error ? <Notice tone="bad" onRetry={reload}>{error}</Notice> : <p className={ui.empty}>Đang tải job…</p>
  const { progress_current: done, progress_total: total } = job
  const facts: [string, string][] = [
    ['Tổng số chunk', num(job, 'total_chunks')], ['Chunk đã nhúng', num(job, 'embedded')], ['Chunk đã xóa', num(job, 'deleted')],
    ['Bản sửa tay được giữ', num(job, 'manual_kept')], ['Bản sửa tay bị tắt tìm kiếm', num(job, 'manual_switched_off')],
    ['Bản sửa tay bị ghi đè', num(job, 'manual_overwritten')],
  ]
  return (
    <div className={`${ui.panel} ${ui.panelBody} ${css.stack}`}>
      <div className={css.jobHead}>
        <h2>{String(job.summary.so_hieu ?? job.doc_id)}</h2>
        <Tag tone={TONES[job.status]}>{open && job.cancel_requested ? 'Đang hủy' : JOB_LABELS[job.status]}</Tag>
        <span className={`mono ${css.id}`}>{job.doc_id}</span>
      </div>
      {error && <Notice tone="warn">{error}</Notice>}
      <div>
        <div className={css.progress} role="progressbar" aria-label="Tiến độ nhúng" aria-valuemin={0} aria-valuemax={total} aria-valuenow={done}>
          <i style={{ width: `${total ? (done / total) * 100 : 0}%` }} /></div>
        <p className="mono" role="status">{fmtInt(done)} / {fmtInt(total)} chunks</p>
      </div>
      <p className="muted">Tạo lúc {fmtDateTime(job.created_at)} bởi {job.created_by}{job.finished_at && `, kết thúc lúc ${fmtDateTime(job.finished_at)}`}</p>
      {job.error_message && <Notice tone="bad">{job.error_message}</Notice>}
      {(job.status === 'failed' || job.status === 'cancelled') && <p>Không có chunk nào trong cơ sở dữ liệu bị thay đổi.</p>}
      {job.status === 'succeeded' && (
        <>
          <dl className={css.cards}>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}</dl>
          <Notice tone={job.result?.is_active === false ? 'warn' : undefined}>{job.result?.is_active === false
            ? 'Văn bản đang tắt nên chưa được dùng để trả lời.' : 'Văn bản đang bật, nội dung mới đã được dùng để trả lời.'}{' '}
            <a className={ui.button} href={`#/documents/${job.doc_id}`}>Mở trong Kho văn bản</a></Notice>
        </>
      )}
      <div className={css.actions}>
        {open && <GuardedButton need="editor" className={ui.button} disabled={job.cancel_requested} onClick={() => { setFailure(null); setConfirming(true) }}>Hủy job</GuardedButton>}
        <button type="button" className={ui.button} onClick={onLeave}>{job.status === 'succeeded' ? 'Nạp văn bản khác' : 'Về bước nạp'}</button>
      </div>
      {confirming && open && (
        <ConfirmModal title="Hủy job nạp?" confirmLabel="Hủy job" danger busy={busy} error={failure} onConfirm={cancel} onClose={() => setConfirming(false)}>
          <p>Job dừng sau lô đang nhúng. Dữ liệu hiện có của văn bản được giữ nguyên.</p>
        </ConfirmModal>
      )}
    </div>
  )
}

export function JobHistory() {
  const [offset, setOffset] = useState(0)
  const { data, error, loading, reload } = useQuery(`jobs:${offset}`, (signal) => getJobs(offset, signal))
  return (
    <>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {!data ? loading && <p className={ui.empty}>Đang tải lịch sử…</p> : (
        <>
          <div className={`${ui.panel} ${css.scroll}`} aria-busy={loading}>
            <table className={ui.table}>
              <thead><tr><th>Thời gian</th><th>Văn bản</th><th>Trạng thái</th><th className={ui.num}>Tiến độ</th><th>Người tạo</th></tr></thead>
              <tbody>
                {data.rows.map((j) => (
                  <tr key={j.job_id} className={ui.rowLink} onClick={() => navigate('ingestion', j.job_id)}>
                    <td className="mono">{fmtDateTime(j.created_at)}</td>
                    <td><button type="button" className={ui.linkButton}>{String(j.summary.so_hieu ?? j.doc_id)}<span className={`mono ${css.id}`}>{j.doc_id}</span></button></td>
                    <td><Tag tone={TONES[j.status]}>{JOB_LABELS[j.status]}</Tag></td>
                    <td className={ui.num}>{fmtInt(j.progress_current)} / {fmtInt(j.progress_total)}</td>
                    <td>{j.created_by}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.rows.length === 0 && <p className={ui.empty}>Chưa có job nạp nào.</p>}
          </div>
          <div className={css.foot}>
            <span className="mono muted">{data.rows.length === 0 ? '0' : `${offset + 1}–${offset + data.rows.length}`} / {fmtInt(data.total)} job</span>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang trước" disabled={offset === 0 || loading}
              onClick={() => setOffset(Math.max(0, offset - JOB_PAGE_SIZE))}><ChevronLeft size={16} /></button>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang sau" disabled={offset + JOB_PAGE_SIZE >= data.total || loading}
              onClick={() => setOffset(offset + JOB_PAGE_SIZE)}><ChevronRight size={16} /></button>
          </div>
        </>
      )}
    </>
  )
}
