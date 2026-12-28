import { ChevronLeft, ChevronRight, Search } from 'lucide-react'
import { useEffect, useState } from 'react'
import { PAGE_SIZE, getLogs, logParams } from '../../api/client'
import type { LogQuery, Status, WarningFilter } from '../../api/types'
import { Notice, StatusPill, Tag, WarningTag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { EMPTY_QUERY } from '../../lib/drilldown'
import { STATUSES, fmtDateTime, fmtInt, fmtMs, fmtScore } from '../../lib/format'
import { navigate } from '../../lib/route'
import { TraceDrawer } from './TraceDrawer'
import css from './Traces.module.css'

const SENSITIVE = { minScore: '0.45', maxScore: '0.55', maxExclusive: false }
const SEARCH_DELAY_MS = 350

interface Props {
  query: LogQuery
  onQuery: (q: LogQuery) => void
  traceId: number | null
  providers: string[]
  onPlayground: (question: string) => void
}

export function Traces({ query, onQuery, traceId, providers, onPlayground }: Props) {
  const [search, setSearch] = useState(query.search)
  const { data, error, loading, reload } = useQuery(logParams(query).toString(), (signal) => getLogs(query, signal))
  const set = (patch: Partial<LogQuery>) => onQuery({ ...query, ...patch, offset: 0 })

  useEffect(() => {
    if (search === query.search) return
    const timer = setTimeout(() => onQuery({ ...query, search, offset: 0 }), SEARCH_DELAY_MS)
    return () => clearTimeout(timer)
  }, [search, query, onQuery])

  const toggle = (s: Status) =>
    set({ statuses: query.statuses.includes(s) ? query.statuses.filter((x) => x !== s) : [...query.statuses, s] })
  const sensitive = query.minScore === SENSITIVE.minScore && query.maxScore === SENSITIVE.maxScore && !query.maxExclusive
  const filtered = logParams({ ...query, offset: 0 }).toString() !== logParams(EMPTY_QUERY).toString()
  const total = data?.total ?? 0

  return (
    <>
      <div className={ui.pageHead}>
        <h1>Nhật ký &amp; Trace</h1>
        {filtered && <button type="button" className={ui.button} onClick={() => { setSearch(''); onQuery(EMPTY_QUERY) }}>Xóa lọc</button>}
      </div>
      <div className={css.filters}>
        <input className={`${ui.input} ${css.search}`} type="search" placeholder="Tìm trong câu hỏi" aria-label="Tìm trong câu hỏi"
          maxLength={200} value={search} onChange={(e) => setSearch(e.target.value)} />
        <details className={css.menu} onBlur={(e) => { if (!e.currentTarget.contains(e.relatedTarget)) e.currentTarget.open = false }}>
          <summary className={ui.button}>Trạng thái{query.statuses.length > 0 && ` (${query.statuses.length})`}</summary>
          <div className={css.options}>
            {STATUSES.map((s) => (
              <label key={s}><input type="checkbox" checked={query.statuses.includes(s)} onChange={() => toggle(s)} /><StatusPill status={s} /></label>
            ))}
          </div>
        </details>
        <select className={`${ui.input} ${css.select}`} aria-label="Provider" value={query.provider} onChange={(e) => set({ provider: e.target.value })}>
          <option value="">Mọi provider</option>
          {providers.map((p) => <option key={p}>{p}</option>)}
        </select>
        <select className={`${ui.input} ${css.select}`} aria-label="Cảnh báo" value={query.warning}
          onChange={(e) => set({ warning: e.target.value as WarningFilter | '' })}>
          <option value="">Mọi cảnh báo</option>
          <option value="any">Có cảnh báo</option>
          <option value="ocr_noisy_table">Bảng OCR nhiễu</option>
          <option value="unverified">Chưa xác minh</option>
        </select>
        <div className={css.range}>
          <input className={`${ui.input} mono`} type="number" min={0} max={1} step={0.01} placeholder="Từ" aria-label="Điểm từ"
            value={query.minScore} onChange={(e) => set({ minScore: e.target.value })} />
          <input className={`${ui.input} mono`} type="number" min={0} max={1} step={0.01} placeholder="Đến" aria-label="Điểm đến"
            value={query.maxScore} onChange={(e) => set({ maxScore: e.target.value, maxExclusive: false })} />
          <button type="button" className={`${ui.button} ${sensitive ? ui.primary : ''}`} aria-pressed={sensitive}
            onClick={() => set(sensitive ? { minScore: '', maxScore: '', maxExclusive: false } : SENSITIVE)}>Vùng nhạy cảm 0.45–0.55</button>
        </div>
        <div className={css.range}>
          <input className={ui.input} type="date" aria-label="Từ ngày" max={query.dateTo || undefined} value={query.dateFrom} onChange={(e) => set({ dateFrom: e.target.value, fromOverview: false })} />
          <input className={ui.input} type="date" aria-label="Đến ngày" min={query.dateFrom || undefined} value={query.dateTo} onChange={(e) => set({ dateTo: e.target.value, fromOverview: false })} />
        </div>
      </div>
      {(query.maxExclusive || query.fromOverview) && (
        <p className={css.hint}>
          {query.maxExclusive && (
            <span>
              Điểm {query.minScore && <>từ <span className="mono">{query.minScore}</span> đến </>}dưới <span className="mono">{query.maxScore}</span>.
            </span>
          )}
          {query.fromOverview && <span>Nhật ký lọc trọn ngày nên có thể nhiều lượt hơn số ở Tổng quan.</span>}
        </p>
      )}
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {!data ? loading && <p className={ui.empty}>Đang tải nhật ký…</p> : (
        <>
          <div className={`${ui.panel} ${css.scroll} ${loading ? css.stale : ''}`} aria-busy={loading}>
            <table className={`${ui.table} ${css.table}`}>
              <thead>
                <tr>
                  <th className={css.time}>Thời gian</th><th>Câu hỏi</th><th className={css.status}>Trạng thái</th>
                  <th className={`${ui.num} ${css.score}`}>Top score</th><th className={css.provider}>Provider</th>
                  <th className={`${ui.num} ${css.latency}`}>Độ trễ</th><th className={css.warnings}>Cảnh báo</th>
                </tr>
              </thead>
              <tbody>
                {data.rows.map((r) => (
                  <tr key={r.id} onClick={() => navigate('traces', r.id)}>
                    <td className="mono">{fmtDateTime(r.created_at)}</td>
                    <td>
                      <button type="button" className={css.question} title={r.question ?? undefined}>
                        <span>{r.question ?? '(không tìm thấy câu hỏi)'}</span>
                        {r.rewritten && <Tag tone="info">Rewritten</Tag>}
                      </button>
                    </td>
                    <td><StatusPill status={r.status} /></td>
                    <td className={ui.num}>{fmtScore(r.top_score)}</td>
                    <td title={r.provider ?? undefined}>
                      <div className={css.providerCell}>
                        <span className={`mono ${css.ellipsis}`}>{r.provider ?? '–'}</span>
                        {r.is_fallback && <Tag tone="fallback">Dự phòng</Tag>}
                      </div>
                    </td>
                    <td className={ui.num}>{fmtMs(r.wall_ms)}</td>
                    <td>{r.warning_codes.map((c) => <WarningTag key={c} code={c} />)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.rows.length === 0 && (
              <p className={ui.empty}><Search size={16} aria-hidden /><br />{filtered ? 'Không có lượt hỏi nào khớp bộ lọc.' : 'Chưa có lượt hỏi nào.'}</p>
            )}
          </div>
          <div className={css.foot}>
            <span className="mono muted">
              {total === 0 ? '0' : `${fmtInt(query.offset + 1)}–${fmtInt(query.offset + data.rows.length)}`} / {fmtInt(total)} lượt
            </span>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang trước" disabled={query.offset === 0 || loading}
              onClick={() => onQuery({ ...query, offset: Math.max(0, query.offset - PAGE_SIZE) })}><ChevronLeft size={16} /></button>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang sau" disabled={query.offset + PAGE_SIZE >= total || loading}
              onClick={() => onQuery({ ...query, offset: query.offset + PAGE_SIZE })}><ChevronRight size={16} /></button>
          </div>
        </>
      )}
      {traceId !== null && <TraceDrawer key={traceId} id={traceId} onClose={() => navigate('traces')} onPlayground={onPlayground} />}
    </>
  )
}
