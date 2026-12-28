import { CircleCheck, CircleX, FlaskConical } from 'lucide-react'
import { useState } from 'react'
import { ApiError, getPrompts, rollbackPrompt, savePrompt } from '../../api/client'
import type { PromptInfo, PromptKey, Prompts, PromptVersion } from '../../api/types'
import { LineDiff } from '../../components/LineDiff'
import { ConfirmModal, Notice, Segmented, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { fmtDateTime, fmtInt } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import css from './Prompts.module.css'
import { checkRules, type RuleState } from './rules'

export type Drafts = Partial<Record<PromptKey, string>>
const KEYS: { value: PromptKey; label: string }[] = [{ value: 'system_prompt', label: 'Trả lời (system_prompt)' }, { value: 'query_rewrite', label: 'Viết lại câu hỏi (query_rewrite)' }]
const MAX_NOTE = 500

export function RuleList({ rules }: { rules: RuleState[] }) {
  return (
    <ul className={css.rules} aria-label="Luật an toàn">
      {rules.map((r) => (
        <li key={r.code} className={r.ok ? css.ok : css.bad}>
          {r.ok ? <CircleCheck size={15} aria-hidden /> : <CircleX size={15} aria-hidden />}<span className="sr-only">{r.ok ? 'Đạt: ' : 'Chưa đạt: '}</span>{r.label}
        </li>
      ))}
    </ul>
  )
}

interface Props { drafts: Drafts; onDraft: (key: PromptKey, content: string | undefined) => void; onTry: () => void }

/** Bản nháp nằm ở App để không mất khi sang Playground thử rồi quay lại. */
export function PromptOps({ drafts, onDraft, onTry }: Props) {
  const { data, error, loading, reload } = useQuery('prompts', getPrompts)
  const [key, setKey] = useState<PromptKey>('system_prompt')
  const prompt = data?.prompts.find((p) => p.prompt_key === key)
  return (
    <>
      <div className={ui.pageHead}><h1>Prompt Ops</h1><Segmented label="Prompt" value={key} options={KEYS} onChange={setKey} /></div>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {loading && !data && <p className={ui.empty}>Đang tải prompt…</p>}
      {data && prompt && <PromptEditor key={key} all={data} prompt={prompt} draft={drafts[key]} onDraft={(c) => onDraft(key, c)} onChanged={reload} onTry={onTry} />}
    </>
  )
}

type Pending = { kind: 'save' } | { kind: 'rollback'; target: PromptVersion }

function PromptEditor({ all, prompt: p, draft, onDraft, onChanged, onTry }: {
  all: Prompts; prompt: PromptInfo; draft: string | undefined; onDraft: (content: string | undefined) => void; onChanged: () => void; onTry: () => void
}) {
  const active = p.versions.find((v) => v.is_active)
  const [compared, setCompared] = useState<number | null>(null) // null = so với bản nháp
  const [note, setNote] = useState('')
  const [pending, setPending] = useState<Pending | null>(null)
  const [accepted, setAccepted] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  if (!active) return <Notice tone="bad" onRetry={onChanged}>Prompt này chưa có phiên bản nào được bật.</Notice>

  const base = active.content
  const content = draft ?? base
  const dirty = content.trim() !== base
  const rules = checkRules(p, content, all)
  const safe = rules.every((r) => r.ok)
  const history = p.versions.find((v) => v.version === compared && !v.is_active)
  const problem = !dirty ? 'Chưa có thay đổi' : !safe ? 'Chưa đạt luật an toàn' : !note.trim() ? 'Cần ghi chú lý do thay đổi' : null
  const next = pending?.kind === 'rollback' ? pending.target.content : content.trim()
  const open = (action: Pending) => { setAccepted(false); setFailure(null); setDone(null); setPending(action) }

  async function confirm(expected: number) {
    if (!pending) return
    setBusy(true)
    setFailure(null)
    try {
      const result = pending.kind === 'save' ? await savePrompt(p.prompt_key, content.trim(), note.trim(), expected)
        : await rollbackPrompt(p.prompt_key, pending.target.version, expected)
      if (pending.kind === 'save') { onDraft(undefined); setNote('') }
      setCompared(null)
      setDone(`Đã bật v${result.active_version}. Câu hỏi kế tiếp dùng ngay bản này.`)
      setPending(null)
      onChanged()
    } catch (err) {
      setFailure(err instanceof Error ? err.message : String(err))
      if (err instanceof ApiError && err.code === 'version_conflict') { setPending(null); onChanged() }
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className={css.layout}>
      <section className={`${ui.panel} ${css.versions}`} aria-label="Lịch sử phiên bản">
        <ul>
          {p.versions.map((v) => (
            <li key={v.version} className={compared === v.version ? css.picked : undefined}>
              <div><strong className="mono">v{v.version}</strong>{v.is_active && <Tag tone="answered">Đang bật</Tag>}</div>
              <p>{v.change_note}</p>
              <p className="muted">{fmtDateTime(v.created_at)}, {v.created_by}</p>
              {!v.is_active && (
                <div>
                  <button type="button" className={ui.button} aria-pressed={compared === v.version} aria-label={`So sánh v${v.version}`}
                    onClick={() => setCompared(compared === v.version ? null : v.version)}>So sánh</button>
                  <GuardedButton need="super_admin" className={ui.button} aria-label={`Quay lại v${v.version}`} onClick={() => open({ kind: 'rollback', target: v })}>Quay lại bản này</GuardedButton>
                </div>
              )}
            </li>
          ))}
        </ul>
      </section>
      <div className={css.stack}>
        {done && <Notice>{done}</Notice>}
        {failure && !pending && <Notice tone="bad">{failure}</Notice>}
        {!p.matches_file && <Notice tone="warn">Bản đang bật khác file trong thư mục prompts/. Lệnh rag.cli và bộ đánh giá vẫn dùng file, nên kết quả đánh giá không phản ánh bản này.</Notice>}
        <section className={css.stack}>
          <label className={css.field}>Bản nháp
            <textarea className={css.textarea} spellCheck={false} value={content} onChange={(e) => { onDraft(e.target.value); setDone(null) }} />
          </label>
          <p className="mono muted">{fmtInt([...content].length)} / {fmtInt(all.max_chars)} ký tự</p>
          <RuleList rules={rules} />
          <label className={css.field}>Ghi chú thay đổi (bắt buộc)
            <input className={ui.input} maxLength={MAX_NOTE} value={note} onChange={(e) => setNote(e.target.value)} />
          </label>
          <div className={css.actions}>
            <span className="muted">{problem}</span>
            <button type="button" className={ui.button} disabled={!dirty} onClick={() => onDraft(undefined)}>Bỏ bản nháp</button>
            {p.prompt_key === 'system_prompt' && <GuardedButton need="editor" className={ui.button} disabled={!dirty || !safe} onClick={onTry}><FlaskConical size={15} aria-hidden />Thử trong Playground</GuardedButton>}
            <GuardedButton need="super_admin" className={`${ui.button} ${ui.primary}`} disabled={problem !== null} onClick={() => open({ kind: 'save' })}>Lưu và bật</GuardedButton>
          </div>
        </section>
        {(history || dirty) && (
          <section className={css.stack}>
            <h2>{history ? `Từ v${history.version} sang bản đang bật v${active.version}` : `Từ bản đang bật v${active.version} sang bản nháp`}</h2>
            {history ? <LineDiff key={history.version} before={history.content} after={base} /> : <LineDiff key="draft" before={base} after={content.trim()} />}
          </section>
        )}
      </div>
      {pending && (
        <ConfirmModal wide danger title={pending.kind === 'save' ? `Bật bản mới của ${p.prompt_key}?` : `Quay lại v${pending.target.version} của ${p.prompt_key}?`}
          confirmLabel={pending.kind === 'save' ? 'Lưu và bật' : 'Quay lại bản này'} busy={busy} disabled={!accepted} error={failure}
          onConfirm={() => confirm(active.version)} onClose={() => setPending(null)}>
          <p>Thay cho v{active.version} đang bật:</p>
          <LineDiff before={base} after={next} />
          <label className={css.check}><input type="checkbox" checked={accepted} disabled={busy} onChange={(e) => setAccepted(e.target.checked)} />
            Tôi hiểu bản này áp dụng ngay cho mọi câu hỏi của sinh viên</label>
        </ConfirmModal>
      )}
    </div>
  )
}
