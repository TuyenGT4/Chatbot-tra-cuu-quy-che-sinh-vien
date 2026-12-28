import { useEffect, useRef, useState, type FormEvent } from 'react'
import { dryRunChat } from '../../api/client'
import type { DryRunResult } from '../../api/types'
import { AnswerMarkdown } from '../../components/AnswerMarkdown'
import { Notice, Segmented, StatusPill, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { fmtMs, fmtScore } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import css from './Playground.module.css'

type PromptChoice = 'active' | 'draft'
const CHOICES: { value: PromptChoice; label: string }[] = [{ value: 'active', label: 'Prompt đang bật' }, { value: 'draft', label: 'Bản nháp' }]

interface Props { query: string; onQuery: (q: string) => void; draft: string; onDraft: (draft: string) => void }

/** Chạy trọn pipeline cho một câu hỏi. Không tự chạy khi mở, vì mỗi lần bấm tốn một lượt LLM. */
export function DryRun({ query, onQuery, draft, onDraft }: Props) {
  const [choice, setChoice] = useState<PromptChoice>(draft ? 'draft' : 'active')
  const [result, setResult] = useState<DryRunResult | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const pending = useRef<AbortController | null>(null)
  useEffect(() => () => pending.current?.abort(), [])
  const ready = query.trim() !== '' && (choice === 'active' || draft.trim() !== '')

  async function submit(e: FormEvent) {
    e.preventDefault()
    if (!ready || busy) return
    const controller = new AbortController()
    pending.current = controller
    setBusy(true)
    setError(null)
    setResult(null)
    try {
      const data = await dryRunChat(query, choice === 'draft' ? draft : null, controller.signal)
      if (!controller.signal.aborted) setResult(data)
    } catch (err) {
      if (!controller.signal.aborted) setError(err instanceof Error ? err.message : String(err))
    } finally {
      if (!controller.signal.aborted) setBusy(false)
    }
  }

  return (
    <>
      <form className={`${ui.panel} ${css.form}`} onSubmit={submit}>
        <div className={css.ask}>
          <input className={ui.input} placeholder="Nhập câu hỏi cần thử" aria-label="Câu hỏi" value={query} maxLength={1000} onChange={(e) => onQuery(e.target.value)} />
          <GuardedButton need="editor" type="submit" className={`${ui.button} ${ui.primary}`} disabled={busy || !ready}>{busy ? 'Đang sinh câu trả lời…' : 'Thử (1 lượt LLM)'}</GuardedButton>
        </div>
        <div className={css.controls}>
          <div className={css.field}><span>Prompt trả lời</span><Segmented label="Prompt trả lời" value={choice} options={CHOICES} onChange={setChoice} /></div>
        </div>
        {choice === 'draft' && <textarea className={css.draft} aria-label="Prompt nháp" spellCheck={false} placeholder="Dán prompt nháp, hoặc soạn ở Prompt Ops" value={draft} onChange={(e) => onDraft(e.target.value)} />}
        <p className="muted">Dùng ngưỡng Lớp 1 và cách truy xuất của chat thật. Câu hỏi bị Lớp 1 chặn thì không tốn lượt LLM.</p>
      </form>
      {error && <Notice tone="bad">{error}</Notice>}
      {result && <DryRunView result={result} />}
    </>
  )
}

function DryRunView({ result: r }: { result: DryRunResult }) {
  return (
    <div className={css.results}>
      <div className={`${ui.panel} ${css.verdict}`} role="status">
        <StatusPill status={r.status} />
        <Tag tone="info">{r.prompt_version === null ? 'Prompt nháp' : `Prompt v${r.prompt_version}`}</Tag>
        {r.provider && <span className="mono">{r.provider}</span>}
        <span>Dense cao nhất <span className="mono">{fmtScore(r.top_score)}</span> so với ngưỡng <span className="mono">{r.threshold.toFixed(2)}</span></span>
        <span>Truy xuất <span className="mono">{fmtMs(r.timings_ms.retrieve)}</span></span>
        <span>LLM <span className="mono">{fmtMs(r.timings_ms.llm)}</span></span>
      </div>
      <section className={`${ui.panel} ${ui.panelBody}`} aria-label="Câu trả lời"><AnswerMarkdown text={r.answer} /></section>
      {r.warnings.map((w) => <Notice key={w} tone="warn">{w}</Notice>)}
      {r.sources.length > 0 && (
        <section className={`${ui.panel} ${ui.panelBody}`} aria-label="Nguồn trích dẫn">
          <ul className={css.sources}>
            {r.sources.map((s) => (
              <li key={s.chunk_id}><strong>{s.citation}</strong>{s.ocr_noisy_table && <>{' '}<Tag tone="unverified">Bảng OCR nhiễu</Tag></>}
                <span className="muted">{[s.doc_title, s.page && `Trang ${s.page}`].filter(Boolean).join(', ')}</span></li>
            ))}
          </ul>
        </section>
      )}
    </div>
  )
}
