import { useCallback, useEffect, useRef, useState, type FormEvent } from 'react'
import { getDocuments, retrieve } from '../../api/client'
import type { PlaygroundChunk, PlaygroundResult } from '../../api/types'
import { ChunkCard } from '../../components/ChunkCard'
import { Notice, Segmented, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { fmtMs, fmtScore } from '../../lib/format'
import { GuardedButton, useCan } from '../../lib/role'
import { DryRun } from './DryRun'
import css from './Playground.module.css'

const MAX_TOP_K = 20
const TOP_K = [5, 10, 20].map((n) => ({ value: n, label: String(n) }))

function ChunkTags({ chunk: c }: { chunk: PlaygroundChunk }) {
  return (
    <>
      {c.hieu_luc === 'bi_sua_doi'
        ? <Tag tone="error">Đã bị sửa đổi{c.bi_sua_doi_boi && ` bởi ${c.bi_sua_doi_boi}`}</Tag>
        : <Tag tone="answered">{c.hieu_luc === 'con_hieu_luc' ? 'Còn hiệu lực' : c.hieu_luc ?? 'Không rõ hiệu lực'}</Tag>}
      {!c.document_active && <Tag tone="refused_threshold">Văn bản đang tắt</Tag>}
      <Tag tone={c.tim_kiem_mac_dinh ? undefined : 'refused_threshold'}>{c.tim_kiem_mac_dinh ? 'Đang hiện' : 'Đang ẩn khỏi tìm kiếm'}</Tag>
      {c.ap_dung && <Tag title={c.ap_dung}>{c.ap_dung.length > 60 ? `${c.ap_dung.slice(0, 60)}…` : c.ap_dung}</Tag>}
    </>
  )
}

type Mode = 'retrieve' | 'generate'

interface Props {
  seed: string
  /** Bản nháp system_prompt dùng chung với Prompt Ops. */
  draft?: string
  onDraft?: (draft: string) => void
  /** Mở thẳng chế độ sinh câu trả lời (từ Prompt Ops). */
  generate?: boolean
}

/** Mặc định chỉ truy xuất. Chế độ sinh câu trả lời tốn lượt LLM nên phải chủ động chọn và cần quyền Editor. */
export function Playground({ seed, draft = '', onDraft = () => {}, generate = false }: Props) {
  const canGenerate = useCan('editor')
  const [mode, setMode] = useState<Mode>(generate && canGenerate ? 'generate' : 'retrieve')
  const [query, setQuery] = useState(seed)
  return (
    <>
      <div className={ui.pageHead}><h1>Retrieval Playground</h1><span className="muted">{mode === 'retrieve' ? 'Chỉ truy xuất, không gọi LLM, không lưu nhật ký' : 'Tốn 1 lượt LLM mỗi lần thử, không lưu nhật ký'}</span></div>
      <div className={css.modes}>
        <div className={ui.segmented} role="group" aria-label="Chế độ">
          <button type="button" aria-pressed={mode === 'retrieve'} onClick={() => setMode('retrieve')}>Chỉ truy xuất</button>
          <GuardedButton need="editor" aria-pressed={mode === 'generate'} onClick={() => setMode('generate')}>Thử sinh câu trả lời (tốn 1 lượt LLM, không lưu log)</GuardedButton>
        </div>
      </div>
      {mode === 'retrieve' ? <Retrieval seed={seed} query={query} onQuery={setQuery} /> : <DryRun query={query} onQuery={setQuery} draft={draft} onDraft={onDraft} />}
    </>
  )
}

function Retrieval({ seed, query, onQuery: setQuery }: { seed: string; query: string; onQuery: (q: string) => void }) {
  const [threshold, setThreshold] = useState(0.5)
  const [topK, setTopK] = useState(5)
  const [docId, setDocId] = useState('')
  const [hidden, setHidden] = useState(false)
  const [result, setResult] = useState<PlaygroundResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const pending = useRef<AbortController | null>(null)
  const documents = useQuery('documents', getDocuments)

  const run = useCallback(async (body: Parameters<typeof retrieve>[0]) => {
    pending.current?.abort()
    const controller = new AbortController()
    pending.current = controller
    setBusy(true)
    setError(null)
    try {
      const data = await retrieve(body, controller.signal)
      if (!controller.signal.aborted) setResult(data)
    } catch (err) {
      if (!controller.signal.aborted) setError(err instanceof Error ? err.message : String(err))
    } finally {
      if (pending.current === controller) setBusy(false)
    }
  }, [])

  useEffect(() => {
    if (seed) void run({ query: seed, top_k: 5, include_inactive: false, doc_id: null, threshold_preview: 0.5 })
    return () => pending.current?.abort()
  }, [seed, run])

  function submit(e: FormEvent) {
    e.preventDefault()
    if (query.trim()) void run({ query, top_k: topK, include_inactive: hidden, doc_id: docId || null, threshold_preview: threshold })
  }

  // Kéo ngưỡng thì đổi kết luận ngay, không cần truy xuất lại
  const top = result?.top_dense_score ?? null
  const passed = top !== null && top >= threshold

  return (
    <>
      <form className={`${ui.panel} ${css.form}`} onSubmit={submit}>
        <div className={css.ask}>
          <input className={ui.input} placeholder="Nhập câu hỏi cần kiểm tra" aria-label="Câu hỏi" value={query} maxLength={1000}
            onChange={(e) => setQuery(e.target.value)} />
          <button className={`${ui.button} ${ui.primary}`} disabled={busy || !query.trim()}>{busy ? 'Đang truy xuất…' : 'Truy xuất'}</button>
        </div>
        <div className={css.controls}>
          <label className={css.field}><span>Ngưỡng Lớp 1</span>
            <div className={css.row}>
              <input type="range" min={0} max={1} step={0.01} value={threshold} onChange={(e) => setThreshold(Number(e.target.value))} />
              <output className="mono">{threshold.toFixed(2)}</output>
            </div>
          </label>
          <div className={css.field}><span>Top K</span>
            <div className={css.row}>
              <Segmented label="Top K" value={topK} options={TOP_K} onChange={setTopK} />
              <input className={`${ui.input} ${css.topk} mono`} type="number" min={1} max={MAX_TOP_K} required aria-label="Top K tùy chọn"
                value={topK || ''} onChange={(e) => setTopK(Math.min(MAX_TOP_K, Math.trunc(Number(e.target.value))))} />
            </div>
          </div>
          <label className={`${css.field} ${css.docField}`}><span>Văn bản</span>
            <select className={`${ui.input} ${css.doc}`} value={docId} onChange={(e) => setDocId(e.target.value)}>
              <option value="">Tất cả văn bản</option>
              {documents.data?.map((d) => <option key={d.doc_id} value={d.doc_id}>{d.so_hieu ?? d.doc_id} · {d.doc_title}</option>)}
            </select>
          </label>
          <label className={css.check}>
            <input type="checkbox" checked={hidden} onChange={(e) => setHidden(e.target.checked)} />
            <span>Bao gồm cả chunk đang bị ẩn (<code className="mono">tim_kiem_mac_dinh = false</code>)</span>
          </label>
        </div>
        {hidden && (
          <p className="muted">Điểm BM25 có thể lệch nhẹ so với chat thật vì tập văn bản mở rộng ra toàn bộ chunk. Lần chạy đầu mất thêm vài giây để dựng chỉ mục.</p>
        )}
      </form>
      {error && <Notice tone="bad">{error}</Notice>}
      {result && (
        <div className={busy ? css.stale : undefined} aria-busy={busy}>
          <div className={`${ui.panel} ${css.verdict}`} role="status">
            <span>Lớp 1 <strong className={passed ? css.pass : css.block}>{passed ? 'ĐẠT' : 'BỊ CHẶN'}</strong></span>
            <span>Dense cao nhất <span className="mono">{fmtScore(top)}</span> so với ngưỡng <span className="mono">{threshold.toFixed(2)}</span></span>
            <span>Truy xuất <span className="mono">{fmtMs(result.retrieve_ms)}</span></span>
            <span><span className="mono">{result.chunks.length}</span> chunk</span>
            {result.include_inactive && <Tag tone="unverified">Gồm chunk ẩn, khác chat thật</Tag>}
          </div>
          {result.chunks.length === 0 ? <p className={ui.empty}>Không truy xuất được chunk nào. Thử bỏ lọc văn bản hoặc bật chunk đang bị ẩn.</p> : (
            <div className={css.results}>
              {result.chunks.map((c) => <ChunkCard key={c.chunk_id} chunk={c} threshold={threshold} tags={<ChunkTags chunk={c} />} expanded />)}
            </div>
          )}
        </div>
      )}
    </>
  )
}
