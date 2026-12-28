import { RefreshCw } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import { getDocuments, reindex, setDocumentActive } from '../../api/client'
import type { AdminDocument, ReindexReport } from '../../api/types'
import { ConfirmModal, Notice, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { fmtDate, fmtDateTime, fmtInt, fmtSyncTime } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import css from './Documents.module.css'

type Action = { kind: 'reindex' } | { kind: 'toggle'; doc: AdminDocument }
const nameOf = (d: AdminDocument) => d.so_hieu ?? d.doc_id

/** Phạm vi ảnh hưởng tính theo chunk đang (hoặc sẽ) tìm được, không theo tổng số chunk của văn bản. */
export function impactText(action: Action): string {
  if (action.kind === 'reindex') {
    return 'Đồng bộ cờ tìm kiếm của mọi chunk theo chunks.jsonl và trạng thái văn bản hiện tại, rồi dựng lại chỉ mục BM25. Không tính lại embedding.'
  }
  const { doc } = action
  if (doc.is_active) {
    return `Tắt ${nameOf(doc)} sẽ loại ${doc.active_chunks} chunk khỏi kết quả tìm kiếm ngay lập tức và dựng lại chỉ mục BM25.`
  }
  if (doc.eligible_chunks === 0) {
    return `Bật ${nameOf(doc)} không thêm chunk nào vào tìm kiếm: cả ${doc.total_chunks} chunk đã bị loại từ chunks.jsonl.`
  }
  const count = doc.eligible_chunks === null ? 'các chunk hợp lệ' : `${doc.eligible_chunks} / ${doc.total_chunks} chunk`
  return `Bật ${nameOf(doc)} sẽ đưa ${count} vào kết quả tìm kiếm và dựng lại chỉ mục BM25. Chunk vốn bị loại vẫn ẩn.`
}

interface Props {
  syncedAt: string | null
  /** Văn bản cần làm nổi khi mở từ Tổng quan. */
  highlight: string | null
  onSynced: (report: ReindexReport) => void
}

export function Documents({ syncedAt, highlight, onSynced }: Props) {
  const { data, error, loading, reload } = useQuery('documents', getDocuments)
  const [action, setAction] = useState<Action | null>(null)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const [done, setDone] = useState<{ label: string; report: ReindexReport } | null>(null)

  const highlighted = useRef<HTMLTableRowElement>(null)
  const loaded = data !== null
  useEffect(() => { if (loaded) highlighted.current?.scrollIntoView({ block: 'center' }) }, [loaded, highlight])

  const open = (next: Action) => { setFailure(null); setAction(next) }

  async function confirm() {
    if (!action) return
    setBusy(true)
    setFailure(null)
    try {
      const report = action.kind === 'reindex' ? await reindex() : await setDocumentActive(action.doc.doc_id, !action.doc.is_active)
      const label = action.kind === 'reindex' ? 'Đã đồng bộ lại BM25' : `Đã ${action.doc.is_active ? 'tắt' : 'bật'} ${nameOf(action.doc)}`
      setDone({ label, report })
      setAction(null)
      onSynced(report)
    } catch (err) {
      setFailure(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
      reload() // cả khi lỗi: hết thời gian chờ thì máy chủ vẫn có thể đã đổi xong
    }
  }

  return (
    <>
      <div className={ui.pageHead}>
        <h1>Kho văn bản</h1>
        <div className={css.actions}>
          {syncedAt && <span className={css.sync} title={fmtDateTime(syncedAt)}>Đồng bộ lúc <span className="mono">{fmtSyncTime(syncedAt)}</span></span>}
          <GuardedButton need="editor" className={ui.button} onClick={() => open({ kind: 'reindex' })}><RefreshCw size={15} aria-hidden />Đồng bộ lại BM25 (Reindex)</GuardedButton>
        </div>
      </div>
      {done && (
        <div className={css.message}>
          <Notice>
            {done.label}: đổi {fmtInt(done.report.changed)} chunk, còn {fmtInt(done.report.searchable)} chunk tìm được
            {done.report.bm25_last_synced_at && `, BM25 đồng bộ lúc ${fmtDateTime(done.report.bm25_last_synced_at)}`}.
          </Notice>
          {done.report.missing_in_db > 0 && (
            <Notice tone="warn">{done.report.missing_in_db} chunk trong file chưa có trong cơ sở dữ liệu, cần chạy <code>python -m rag.ingest</code>.</Notice>
          )}
        </div>
      )}
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {!data ? loading && <p className={ui.empty}>Đang tải danh sách văn bản…</p> : (
        <div className={ui.panel}>
          <table className={ui.table}>
            <thead>
              <tr>
                <th>Văn bản</th><th>Hiệu lực</th><th className={ui.num}>Chunk tìm được / tổng</th>
                <th className={ui.num}>Chunk OCR nhiễu</th><th>Đang bật</th><th><span className="sr-only">Chunk</span></th>
              </tr>
            </thead>
            <tbody>
              {data.map((d) => (
                <tr key={d.doc_id} ref={d.doc_id === highlight ? highlighted : undefined} aria-current={d.doc_id === highlight || undefined}
                  className={`${d.is_active ? '' : css.off} ${d.doc_id === highlight ? css.highlight : ''}`}>
                  <td><span className="mono">{nameOf(d)}</span>{d.managed_by === 'console' && <>{' '}<Tag tone="info" title="rag.ingest bỏ qua văn bản này, trừ khi thêm --force-override">Nạp qua trang quản trị</Tag></>}<span className={css.title}>{d.doc_title}</span></td>
                  <td><span className="mono">{fmtDate(d.effective_date)}</span><span className={css.apply}>{d.ap_dung}</span></td>
                  <td className={ui.num}>{d.active_chunks} / {d.total_chunks}</td>
                  <td className={ui.num}>{d.noisy_table_chunks}</td>
                  <td>
                    <GuardedButton need="editor" role="switch" aria-checked={d.is_active} aria-label={`Bật ${nameOf(d)}`} className={css.switch}
                      onClick={() => open({ kind: 'toggle', doc: d })} />
                  </td>
                  <td><a className={ui.button} href={`#/chunks/${d.doc_id}`} aria-label={`Xem chunks của ${nameOf(d)}`}>Xem chunks</a></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {action && (
        <ConfirmModal
          title={action.kind === 'reindex' ? 'Đồng bộ lại BM25?' : `${action.doc.is_active ? 'Tắt' : 'Bật'} ${nameOf(action.doc)}?`}
          confirmLabel={action.kind === 'reindex' ? 'Đồng bộ lại' : action.doc.is_active ? 'Tắt văn bản' : 'Bật văn bản'}
          danger={action.kind === 'toggle' && action.doc.is_active}
          busy={busy} error={failure} onConfirm={confirm} onClose={() => setAction(null)}>
          <p>{impactText(action)}</p>
          <p className="muted">Việc dựng lại mất vài giây. Chatbot vẫn trả lời trong lúc này.</p>
        </ConfirmModal>
      )}
    </>
  )
}
