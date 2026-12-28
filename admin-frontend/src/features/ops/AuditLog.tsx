import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useState } from 'react'
import { PAGE_SIZE, auditParams, getAuditLogs } from '../../api/client'
import type { AuditQuery, AuditRow, Snapshot } from '../../api/types'
import { Drawer, Notice } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { WordDiff } from '../../components/WordDiff'
import { useQuery } from '../../hooks/useQuery'
import { ACTION_LABELS, NONE, fmtDateTime, fmtInt } from '../../lib/format'
import css from './Ops.module.css'

const EMPTY: AuditQuery = { action: '', admin: '', dateFrom: '', dateTo: '', offset: 0 }

/** Các trường khác nhau giữa hai bản, bỏ mốc cập nhật vì luôn đổi. */
export function changedKeys(before: Snapshot, after: Snapshot): string[] {
  const keys = new Set([...Object.keys(before ?? {}), ...Object.keys(after ?? {})])
  keys.delete('updated_at')
  return [...keys].filter((k) => JSON.stringify(before?.[k]) !== JSON.stringify(after?.[k]))
}

const text = (v: unknown): string => (v == null ? NONE : typeof v === 'string' ? v : JSON.stringify(v, null, 2))

export function AuditLog() {
  const [query, setQuery] = useState(EMPTY)
  const [open, setOpen] = useState<AuditRow | null>(null)
  const params = auditParams(query)
  const { data, error, loading, reload } = useQuery(params, (signal) => getAuditLogs(params, signal))
  const set = (patch: Partial<AuditQuery>) => setQuery((q) => ({ ...q, offset: 0, ...patch }))
  return (
    <>
      <div className={css.filters}>
        <select className={ui.input} aria-label="Thao tác" value={query.action} onChange={(e) => set({ action: e.target.value })}>
          <option value="">Mọi thao tác</option>
          {Object.entries(ACTION_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
        <input className={ui.input} placeholder="Người thực hiện" aria-label="Người thực hiện" maxLength={64} value={query.admin} onChange={(e) => set({ admin: e.target.value })} />
        <input className={ui.input} type="date" aria-label="Từ ngày" max={query.dateTo || undefined} value={query.dateFrom} onChange={(e) => set({ dateFrom: e.target.value })} />
        <input className={ui.input} type="date" aria-label="Đến ngày" min={query.dateFrom || undefined} value={query.dateTo} onChange={(e) => set({ dateTo: e.target.value })} />
      </div>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {!data ? loading && <p className={ui.empty}>Đang tải nhật ký kiểm toán…</p> : (
        <>
          <div className={`${ui.panel} ${css.scroll}`} aria-busy={loading}>
            <table className={ui.table}>
              <thead><tr><th>Thời gian</th><th>Người thực hiện</th><th>Thao tác</th><th>Đối tượng</th><th>IP</th></tr></thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} className={ui.rowLink} onClick={() => setOpen(r)}>
                    <td className="mono">{fmtDateTime(r.created_at)}</td>
                    <td>{r.admin_username}</td>
                    <td><button type="button" className={ui.linkButton}>{ACTION_LABELS[r.action] ?? r.action}</button></td>
                    <td className={`mono ${css.target}`}>{r.target_id ?? NONE}</td>
                    <td className="mono">{r.ip_address ?? NONE}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.rows.length === 0 && <p className={ui.empty}>Không có thao tác nào khớp bộ lọc.</p>}
          </div>
          <div className={css.foot}>
            <span className="mono muted">{data.rows.length === 0 ? '0' : `${query.offset + 1}–${query.offset + data.rows.length}`} / {fmtInt(data.total)} thao tác</span>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang trước" disabled={query.offset === 0 || loading}
              onClick={() => set({ offset: Math.max(0, query.offset - PAGE_SIZE) })}><ChevronLeft size={16} /></button>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang sau" disabled={query.offset + PAGE_SIZE >= data.total || loading}
              onClick={() => set({ offset: query.offset + PAGE_SIZE })}><ChevronRight size={16} /></button>
          </div>
        </>
      )}
      {open && <AuditDrawer row={open} onClose={() => setOpen(null)} />}
    </>
  )
}

export function AuditDrawer({ row: r, onClose }: { row: AuditRow; onClose: () => void }) {
  const keys = changedKeys(r.before_json, r.after_json)
  return (
    <Drawer title={ACTION_LABELS[r.action] ?? r.action} onClose={onClose}>
      <p className={css.summary}>{fmtDateTime(r.created_at)}, {r.admin_username}{r.target_id && <span className="mono"> {r.target_id}</span>}</p>
      {keys.length === 0 && <p className={ui.empty}>Thao tác này không làm thay đổi giá trị nào.</p>}
      {keys.map((k) => {
        const [before, after] = [r.before_json?.[k], r.after_json?.[k]]
        return (
          <section key={k} className={css.change}>
            <h3 className="mono">{k}</h3>
            {typeof before === 'string' && typeof after === 'string' ? <WordDiff before={before} after={after} /> : (
              <div className={css.pair}><div><span>Trước</span><pre>{text(before)}</pre></div><div><span>Sau</span><pre>{text(after)}</pre></div></div>
            )}
          </section>
        )
      })}
    </Drawer>
  )
}
