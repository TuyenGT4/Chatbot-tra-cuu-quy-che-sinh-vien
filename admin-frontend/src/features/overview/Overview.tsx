import type { ReactNode } from 'react'
import { getOverview } from '../../api/client'
import type { Days, LatencyKey, LogQuery, Overview as Data, Status } from '../../api/types'
import { Notice, Panel, Segmented, StatusPill, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { bucketQuery, statusQuery } from '../../lib/drilldown'
import { STATUS_LABELS, fmtDateTime, fmtInt, fmtMs, fmtPct } from '../../lib/format'
import { navigate } from '../../lib/route'
import { Histogram } from './Histogram'
import css from './Overview.module.css'

const WINDOWS: { value: Days; label: string }[] = [
  { value: '1', label: '24 giờ' }, { value: '7', label: '7 ngày' }, { value: '30', label: '30 ngày' }, { value: 'all', label: 'Tất cả' },
]
const LATENCY_ROWS: { key: LatencyKey; label: string }[] = [
  { key: 'rewrite', label: 'Viết lại câu hỏi' }, { key: 'retrieve', label: 'Truy xuất' },
  { key: 'ttft', label: 'Chờ chữ đầu từ LLM' }, { key: 'wall', label: 'Toàn lượt' },
]

function Kpi({ title, values, children }: { title: string; values: { label: string; value: string }[]; children: ReactNode }) {
  return (
    <section className={css.kpi}>
      <h2>{title}</h2>
      <div className={css.values}>
        {values.map((v) => <div key={v.label}><strong>{v.value}</strong><span>{v.label}</span></div>)}
      </div>
      <p>{children}</p>
    </section>
  )
}

interface Props {
  days: Days
  onDays: (days: Days) => void
  onDrillDown: (query: LogQuery) => void
}

export function Overview({ days, onDays, onDrillDown }: Props) {
  const { data, error, loading, reload } = useQuery(days, (signal) => getOverview(days, signal))
  return (
    <>
      <div className={ui.pageHead}>
        <h1>Tổng quan</h1>
        <Segmented label="Khoảng thời gian" value={days} options={WINDOWS} onChange={onDays} />
      </div>
      <div className={`${css.stack} ${loading && data ? css.stale : ''}`} aria-busy={loading}>
        {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
        {data ? <Content data={data} onDrillDown={onDrillDown} /> : loading && <p className={ui.empty}>Đang tải số liệu…</p>}
      </div>
    </>
  )
}

function Content({ data: d, onDrillDown }: { data: Data; onDrillDown: Props['onDrillDown'] }) {
  const status = (s: Status) => d.status.find((x) => x.status === s) ?? { count: 0, pct: 0 }
  const { wall } = d.latency_ms
  return (
    <>
      <div className={css.kpis}>
        <Kpi title="Lượt hỏi" values={[
          { label: 'tổng lượt', value: fmtInt(d.totals.turns) },
          { label: 'trả lời có trích dẫn', value: fmtPct(status('answered').pct) },
        ]}>
          {fmtInt(d.totals.sessions)} phiên
          {d.totals.unanswered_questions > 0 && `, ${fmtInt(d.totals.unanswered_questions)} câu hỏi không có câu trả lời`}
        </Kpi>
        <Kpi title="Từ chối" values={[
          { label: 'Lớp 1 (ngưỡng)', value: fmtPct(status('refused_threshold').pct) },
          { label: 'Lớp 2 (LLM)', value: fmtPct(status('refused_llm').pct) },
        ]}>
          {fmtInt(status('refused_threshold').count)} lượt ở Lớp 1, {fmtInt(status('refused_llm').count)} lượt ở Lớp 2
        </Kpi>
        <Kpi title="Cần kiểm tra" values={[
          { label: 'chưa xác minh', value: fmtPct(d.warnings.unverified.pct) },
          { label: 'bảng OCR nhiễu', value: fmtPct(d.warnings.ocr_noisy_table.pct) },
        ]}>
          {fmtInt(d.warnings.unverified.count)} lượt chưa xác minh, {fmtInt(d.warnings.ocr_noisy_table.count)} lượt có bảng nhiễu
        </Kpi>
        <Kpi title="Độ trễ toàn lượt" values={[
          { label: 'P50', value: fmtMs(wall.p50) }, { label: 'P95', value: fmtMs(wall.p95) },
        ]}>
          LLM dự phòng trả lời {fmtPct(d.providers.fallback_pct)} số lượt có LLM
        </Kpi>
      </div>
      <div className={css.columns}>
        <div className={css.column}>
          <Panel title="Phân bố điểm truy xuất cao nhất">
            <Histogram buckets={d.score_histogram.buckets} threshold={d.score_histogram.threshold} noScore={d.score_histogram.no_score}
              onSelect={(b) => onDrillDown(bucketQuery(d.window, b))} />
          </Panel>
          <Panel title="Văn bản được trích dẫn nhiều nhất" flush>
            {d.top_documents.length === 0 ? <p className={ui.empty}>Chưa có câu trả lời nào có trích dẫn trong khoảng này.</p> : (
              <table className={ui.table}>
                <thead><tr><th>Văn bản</th><th className={ui.num}>Lượt trích dẫn</th></tr></thead>
                <tbody>
                  {d.top_documents.map((x) => (
                    <tr key={x.doc_id} className={ui.rowLink} onClick={() => navigate('documents', x.doc_id)}>
                      <td><button type="button" className={`${ui.linkButton} mono`} aria-label={`Xem ${x.so_hieu ?? x.doc_id} trong Kho văn bản`}>{x.so_hieu ?? x.doc_id}</button><span className={css.docTitle}>{x.doc_title}</span></td>
                      <td className={ui.num}>{fmtInt(x.turns)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panel>
        </div>
        <div className={css.column}>
          <Panel title="Kết quả theo trạng thái" flush>
            <table className={ui.table}>
              <thead><tr><th>Trạng thái</th><th className={ui.num}>Lượt</th><th className={ui.num}>Tỷ lệ</th><th className={css.shareCell}><span className="sr-only">Biểu đồ tỷ lệ</span></th></tr></thead>
              <tbody>
                {d.status.map((s) => (
                  <tr key={s.status} {...(s.count > 0 && { className: ui.rowLink, onClick: () => onDrillDown(statusQuery(d.window, s.status)) })}>
                    <td>
                      {s.count > 0 ? (
                        <button type="button" className={ui.linkButton} aria-label={`${STATUS_LABELS[s.status]}: xem ${s.count} lượt trong Nhật ký & Trace`}>
                          <StatusPill status={s.status} />
                        </button>
                      ) : <StatusPill status={s.status} />}
                    </td>
                    <td className={ui.num}>{fmtInt(s.count)}</td>
                    <td className={ui.num}>{fmtPct(s.pct)}</td>
                    <td>{s.count > 0 && <div className={`${css.share} ${css[s.status]}`} style={{ width: `${s.pct}%` }} />}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
          <Panel title="Độ trễ theo chặng" flush>
            <table className={ui.table}>
              <thead><tr><th>Chặng</th><th className={ui.num}>Số lượt</th><th className={ui.num}>P50</th><th className={ui.num}>P95</th></tr></thead>
              <tbody>
                {LATENCY_ROWS.map(({ key, label }) => (
                  <tr key={key}>
                    <td>{label}</td>
                    <td className={ui.num}>{fmtInt(d.latency_ms[key].n)}</td>
                    <td className={ui.num}>{fmtMs(d.latency_ms[key].p50)}</td>
                    <td className={ui.num}>{fmtMs(d.latency_ms[key].p95)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Panel>
          <Panel title="Mô hình trả lời" flush>
            {d.providers.by_provider.length === 0 ? <p className={ui.empty}>Chưa có lượt nào do LLM trả lời.</p> : (
              <table className={ui.table}>
                <tbody>
                  {d.providers.by_provider.map((p) => (
                    <tr key={p.provider + p.is_fallback}>
                      <td><span className="mono">{p.provider}</span> {p.is_fallback && <Tag tone="fallback">Dự phòng</Tag>}</td>
                      <td className={ui.num}>{fmtInt(p.count)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Panel>
          <Panel title="Kho tri thức" aside={d.system.bm25_in_sync ? <Tag tone="answered">BM25 khớp DB</Tag> : <Tag tone="error">BM25 lệch DB</Tag>}>
            <dl className={css.facts}>
              <dt>Văn bản đang bật</dt><dd className="mono">{d.system.active_documents_count} / {d.system.total_documents_count}</dd>
              <dt>Chunk tìm được</dt><dd className="mono">{d.system.active_chunks_count} / {d.system.total_chunks_count}</dd>
              <dt>Chunk trong BM25</dt><dd className="mono">{fmtInt(d.system.bm25_chunk_count)}</dd>
              <dt>Đồng bộ BM25 lần cuối</dt><dd className="mono">{fmtDateTime(d.system.bm25_last_synced_at)}</dd>
            </dl>
          </Panel>
        </div>
      </div>
    </>
  )
}
