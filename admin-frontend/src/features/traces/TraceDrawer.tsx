import { ClipboardList, Copy, FlaskConical } from 'lucide-react'
import { useState } from 'react'
import Markdown, { type Components } from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { getTrace } from '../../api/client'
import type { Trace } from '../../api/types'
import { ChunkCard } from '../../components/ChunkCard'
import { Drawer, Notice, StatusPill, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { rehypeCitations } from '../../lib/citations'
import { STAGE_LABELS, fmtDateTime, fmtMs, fmtPct, latencyStages, rewriteNote } from '../../lib/format'
import { GoldenExport } from './GoldenExport'
import css from './Traces.module.css'

const DEFAULT_THRESHOLD = 0.5 // chỉ dùng cho lượt cũ, khi ngưỡng chưa được lưu
const REMARK = [remarkGfm]
const REHYPE = [rehypeCitations]
const COMPONENTS: Components = {
  mark: ({ node: _node, ...props }) => <span className={css.cite} {...props} />,
  a: ({ node: _node, ...props }) => <a {...props} target="_blank" rel="noopener noreferrer" />,
}

export function TraceDrawer({ id, onClose, onPlayground }: {
  id: number; onClose: () => void; onPlayground: (question: string) => void
}) {
  const { data, error, loading, reload } = useQuery(String(id), (signal) => getTrace(id, signal))
  const asked = data?.question.standalone_question ?? data?.question.content
  const [exporting, setExporting] = useState(false)
  return (
    <>
      <Drawer title={`Lượt hỏi ${id}`} onClose={onClose} actions={data && asked && (
        <>
          <button type="button" className={ui.button} onClick={() => setExporting(true)}><ClipboardList size={15} aria-hidden />Xuất mẫu Golden Set</button>
          <button type="button" className={ui.button} onClick={() => onPlayground(asked)}><FlaskConical size={15} aria-hidden />Mở trong Playground</button>
        </>
      )}>
        {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
        {loading && !data && <p className={ui.empty}>Đang tải chi tiết…</p>}
        {data && <TraceView trace={data} />}
      </Drawer>
      {exporting && data && asked && <GoldenExport trace={data} question={asked} onClose={() => setExporting(false)} />}
    </>
  )
}

export function TraceView({ trace: t }: { trace: Trace }) {
  const threshold = t.retrieval.threshold ?? DEFAULT_THRESHOLD
  const noisy = t.sources.some((s) => s.ocr_noisy_table === true)
  return (
    <>
      <div className={css.meta}>
        <StatusPill status={t.status} />
        {t.provider && <span className="mono">{t.provider}</span>}
        {t.is_fallback && <Tag tone="fallback">Dự phòng</Tag>}
        <span className="mono muted">{fmtDateTime(t.created_at)}</span>
      </div>
      <section className={css.step}>
        <h3>1. Câu hỏi</h3>
        <p className={css.asked}>{t.question.content ?? '(không tìm thấy câu hỏi)'}</p>
        {t.question.standalone_question ? (
          <div className={css.rewrite}><span>Query Rewrite: câu dùng để truy xuất</span>{t.question.standalone_question}</div>
        ) : <p className="muted">{rewriteNote(t.question.rewrite_reason, t.timings_ms.rewrite)}</p>}
        {t.history.length > 0 && (
          <details>
            <summary>{t.history.length} lượt trước đó trong phiên</summary>
            <div className={css.history}>
              {t.history.map((h) => <div key={h.created_at}><strong>{h.question}</strong><p className={css.clamp}>{h.answer}</p></div>)}
            </div>
          </details>
        )}
      </section>
      <Latency timings={t.timings_ms} />
      <section className={css.step}>
        <h3>3. Chunk truy xuất <span className="mono muted">{t.retrieval.chunks.length}</span></h3>
        {!t.retrieval.recorded && (
          <Notice>Lượt này không lưu Top-K và điểm từng chunk, chỉ còn các nguồn đã trích dẫn. Mở trong Playground để truy xuất lại.</Notice>
        )}
        {t.retrieval.chunks.map((c) => (
          <ChunkCard key={c.chunk_id} chunk={c} threshold={threshold} tags={c.cited && <Tag tone="answered">Được trích dẫn</Tag>} />
        ))}
      </section>
      <section className={css.step}>
        <h3>4. Câu trả lời</h3>
        {t.status === 'unverified' && <Notice tone="warn">Không trích dẫn nào khớp với ngữ cảnh đã truy xuất.</Notice>}
        {noisy && <Notice tone="warn">Nguồn có bảng nhiễu OCR, cần đối chiếu số liệu với bản PDF gốc.</Notice>}
        <div className={css.answer}>
          {/* Không bật HTML thô và bỏ ảnh: nội dung do LLM sinh không được chèn mã hay tải tài nguyên ngoài */}
          <Markdown remarkPlugins={REMARK} rehypePlugins={REHYPE} components={COMPONENTS} disallowedElements={['img']}>{t.answer}</Markdown>
        </div>
        {t.warnings.map((w) => <Notice key={w} tone="warn">{w}</Notice>)}
      </section>
      <RawJson value={t} />
    </>
  )
}

function Latency({ timings }: { timings: Record<string, number> }) {
  const stages = latencyStages(timings)
  const total = stages.reduce((sum, s) => sum + s.ms, 0)
  return (
    <section className={css.step}>
      <h3>2. Độ trễ <span className="mono">{fmtMs(timings.wall)}</span></h3>
      {total === 0 ? <p className="muted">Lượt này không lưu thời gian.</p> : (
        <>
          <div className={css.bar} aria-hidden>
            {stages.map((s) => <i key={s.stage} className={css[`${s.stage}Stage`]} style={{ flex: s.ms }} title={`${STAGE_LABELS[s.stage]}: ${fmtMs(s.ms)}`} />)}
          </div>
          <ul className={css.legend}>
            {stages.map((s) => (
              <li key={s.stage}><i className={css[`${s.stage}Stage`]} />{STAGE_LABELS[s.stage]} <span className="mono">{fmtMs(s.ms)}</span> <span className="muted">{fmtPct((s.ms / total) * 100)}</span></li>
            ))}
          </ul>
        </>
      )}
    </section>
  )
}

function RawJson({ value }: { value: unknown }) {
  const [label, setLabel] = useState('Copy')
  const text = JSON.stringify(value, null, 2)
  const copy = () => navigator.clipboard.writeText(text).then(() => setLabel('Đã copy'), () => setLabel('Không copy được'))
  return (
    <section className={css.step}>
      <h3>5. JSON thô <button type="button" className={ui.button} onClick={copy}><Copy size={14} aria-hidden />{label}</button></h3>
      <details><summary>Xem JSON</summary><pre className={css.json}>{text}</pre></details>
    </section>
  )
}
