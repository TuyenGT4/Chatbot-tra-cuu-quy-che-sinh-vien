import { getSystemHealth } from '../../api/client'
import type { SystemHealth } from '../../api/types'
import { Notice, Panel } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { JOB_LABELS, NONE, fmtInt } from '../../lib/format'
import css from './Ops.module.css'

const BACKENDS: Record<SystemHealth['rate_limit_backend'], string> = {
  memory: 'Bộ nhớ của API', redis: 'Redis', memory_fallback: 'Bộ nhớ (Redis lỗi)',
}
const version = (v: number | null | undefined) => (v == null ? NONE : `v${v}`)

export function Runtime() {
  const { data: h, error, loading, reload } = useQuery('system-health', getSystemHealth)
  const job = h?.active_ingestion_job
  const facts: [string, string][] = h ? [
    ['Bộ đếm rate limit', BACKENDS[h.rate_limit_backend]],
    ['Lượt chat đang chạy', `${fmtInt(h.active_chats)} / ${fmtInt(h.max_concurrent_chats)}`],
    ['Thời gian chờ nhúng câu hỏi', `${h.embed_timeout_s} s`],
    ['Chunk trong BM25', fmtInt(h.bm25_chunk_count)],
    ['Phiên bản BM25: API / cơ sở dữ liệu', `${version(h.bm25_loaded_version)} / ${version(h.bm25_index_version)}`],
    ['Prompt trả lời', version(h.prompt_versions.system_prompt)], ['Prompt viết lại câu hỏi', version(h.prompt_versions.query_rewrite)],
  ] : []
  return (
    <div className={css.stack}>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {h?.rate_limit_backend === 'memory_fallback' && <Notice tone="warn">Không kết nối được Redis. API đang tự đếm trong bộ nhớ, nên giới hạn tính riêng cho từng tiến trình.</Notice>}
      {h && h.bm25_loaded_version !== h.bm25_index_version && <Notice tone="warn">API chưa nạp chỉ mục BM25 mới nhất. Việc này tự chạy trong khoảng 30 giây.</Notice>}
      <Panel title="Tài nguyên & Cấu hình Runtime" aside={<button type="button" className={ui.button} disabled={loading} onClick={reload}>Tải lại</button>}>
        {!h && loading ? <p className={ui.empty}>Đang tải cấu hình…</p> : <dl className={css.stats}>
          {facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}
          {h && <div><dt>Job nạp đang mở</dt><dd className="mono">{job
            ? <a href={`#/ingestion/${job.job_id}`}>{job.doc_id}: {JOB_LABELS[job.status]} {job.progress_current}/{job.progress_total}</a> : 'Không có'}</dd></div>}
        </dl>}
      </Panel>
    </div>
  )
}
