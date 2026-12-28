import { Copy, Download } from 'lucide-react'
import { useState } from 'react'
import { exportGolden } from '../../api/client'
import type { GoldenCategory, GoldenResult, Trace } from '../../api/types'
import { ConfirmModal, Notice } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { CATEGORY_LABELS, formatGolden, mergeChunkIds } from '../../lib/golden'
import css from './Traces.module.css'

function download(name: string, text: string): void {
  const url = URL.createObjectURL(new Blob([`${text}\n`], { type: 'application/json' }))
  Object.assign(document.createElement('a'), { href: url, download: name }).click()
  URL.revokeObjectURL(url)
}

/** Người duyệt tự chọn chunk đúng: không tick sẵn, vì chunk được trích dẫn chưa chắc là chunk đúng. */
export function GoldenExport({ trace, question, onClose }: { trace: Trace; question: string; onClose: () => void }) {
  const [ticked, setTicked] = useState<string[]>([])
  const [typed, setTyped] = useState('')
  const [category, setCategory] = useState<GoldenCategory>('dieu_khoan_le')
  const [notes, setNotes] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<GoldenResult | null>(null)
  const [copied, setCopied] = useState('Copy JSON')

  const outOfScope = category === 'ngoai_pham_vi'
  const ids = outOfScope ? [] : mergeChunkIds(ticked, typed)
  const json = result ? formatGolden(result.items) : ''
  const toggle = (id: string) => setTicked((t) => (t.includes(id) ? t.filter((x) => x !== id) : [...t, id]))
  /** Đổi lựa chọn thì mẫu cũ không còn đúng. */
  const change = (apply: () => void) => { apply(); setResult(null); setError(null); setCopied('Copy JSON') }

  async function create() {
    setBusy(true)
    setError(null)
    try {
      setResult(await exportGolden({ message_id: trace.id, expected_chunk_ids: ids, category, notes: notes.trim() || null }))
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <ConfirmModal title="Xuất mẫu Golden Set" confirmLabel="Tạo mẫu" wide busy={busy} disabled={!outOfScope && ids.length === 0}
      error={error} onConfirm={create} onClose={onClose}>
      <p>{question}</p>
      <label className={css.goldenField}>Nhóm câu hỏi
        <select className={ui.input} value={category} onChange={(e) => change(() => setCategory(e.target.value as GoldenCategory))}>
          {Object.entries(CATEGORY_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </label>
      {!outOfScope && (
        <>
          {trace.retrieval.chunks.length > 0 && <fieldset className={css.goldenChunks}>
            <legend>Chunk đúng</legend>
            {trace.retrieval.chunks.map((c) => (
              <label key={c.chunk_id}><input type="checkbox" checked={ticked.includes(c.chunk_id)} onChange={() => change(() => toggle(c.chunk_id))} />
                <span>{c.citation ?? c.chunk_id}{c.cited && ' (được trích dẫn)'}<span className="mono muted">{c.chunk_id}</span></span></label>
            ))}
          </fieldset>}
          <label className={css.goldenField}>Mã chunk khác, nếu truy xuất bỏ sót
            <input className={`${ui.input} mono`} value={typed} onChange={(e) => change(() => setTyped(e.target.value))} />
          </label>
        </>
      )}
      <label className={css.goldenField}>Ghi chú
        <input className={ui.input} maxLength={1000} value={notes} onChange={(e) => change(() => setNotes(e.target.value))} />
      </label>
      {result && (
        <>
          {result.warnings.map((w) => <Notice key={w} tone="warn">{w}</Notice>)}
          <pre className={css.json} aria-label="Mẫu JSON">{json}</pre>
          <div className={css.goldenActions}>
            <button type="button" className={ui.button} onClick={() => navigator.clipboard.writeText(json).then(() => setCopied('Đã copy'), () => setCopied('Không copy được'))}>
              <Copy size={14} aria-hidden />{copied}</button>
            <button type="button" className={ui.button} onClick={() => download(`golden-${result.items[0].id}.json`, json)}><Download size={14} aria-hidden />Tải .json</button>
          </div>
          <p className="muted">Mẫu để verified = false. Hãy duyệt nhãn rồi tự thêm vào bộ đánh giá; công cụ này không ghi file.</p>
        </>
      )}
    </ConfirmModal>
  )
}
