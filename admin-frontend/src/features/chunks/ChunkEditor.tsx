import { useState, type ReactNode } from 'react'
import { ApiError, getChunk, patchChunk } from '../../api/client'
import type { ChunkDetail, ChunkPatchResult, ChunkRow, HieuLuc } from '../../api/types'
import { SafeMarkdown } from '../../components/SafeMarkdown'
import { ConfirmModal, Drawer, Notice, Segmented, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { WordDiff } from '../../components/WordDiff'
import { useQuery } from '../../hooks/useQuery'
import { CONTENT_LABELS, HIEU_LUC_LABELS, NONE, fmtDate, fmtDateTime, fmtInt } from '../../lib/format'
import { GuardedButton, useCan } from '../../lib/role'
import css from './Chunks.module.css'
import { buildPatch, changedFields, draftProblem, estimateTokens, rebase, searchLocked, setHieuLuc, splitText, toDraft, type Draft } from './draft'

type Tab = 'view' | 'edit'
const TABS: { value: Tab; label: string }[] = [{ value: 'view', label: 'Xem & Meta' }, { value: 'edit', label: 'Sửa nội dung' }]
const FIELD_LABELS: Record<keyof Draft, string> = {
  body: 'Nội dung', searchable: 'Cho phép tìm kiếm', noisy: 'Bảng OCR nhiễu', hieuLuc: 'Hiệu lực', apDung: 'Phạm vi áp dụng',
  amendedBy: 'Văn bản sửa đổi',
}
const yesNo = (v: boolean | null) => (v === null ? 'Chưa rõ' : v ? 'Có' : 'Không')
const show = (d: Draft, key: keyof Draft): string => {
  const value = d[key]
  if (key === 'hieuLuc') return HIEU_LUC_LABELS[d.hieuLuc]
  return typeof value === 'string' ? value || NONE : yesNo(value)
}

export function ChunkTags({ chunk: c }: { chunk: ChunkRow }) {
  return (
    <span className={css.tags}>
      <Tag tone={c.tim_kiem_mac_dinh ? 'answered' : undefined}>{c.tim_kiem_mac_dinh ? 'Tìm được' : 'Ẩn'}</Tag>
      {!c.document_active && <Tag>Văn bản đang tắt</Tag>}
      {c.hieu_luc === 'bi_sua_doi' && <Tag tone="error">Bị sửa đổi</Tag>}
      {c.ocr_noisy_table && <Tag tone="unverified">Bảng OCR nhiễu</Tag>}
      {c.manual_override && <Tag tone="info" title={c.updated_by ? `Người sửa: ${c.updated_by}` : undefined}>Đã sửa tay</Tag>}
    </span>
  )
}

interface Props { id: string; onClose: () => void; onSaved: (result: ChunkPatchResult) => void }

export function ChunkDrawer({ id, onClose, onSaved }: Props) {
  const { data, error, reload } = useQuery(id, (signal) => getChunk(id, signal))
  if (data) return <ChunkEditor initial={data} onClose={onClose} onSaved={onSaved} />
  return (
    <Drawer title="Chunk" wide onClose={onClose}>
      {error ? <Notice tone="bad" onRetry={reload}>{error}</Notice> : <p className={ui.empty}>Đang tải chunk…</p>}
    </Drawer>
  )
}

export function ChunkEditor({ initial, onClose, onSaved }: { initial: ChunkDetail } & Omit<Props, 'id'>) {
  const [chunk, setChunk] = useState(initial)
  const [draft, setDraft] = useState(() => toDraft(initial))
  const [tab, setTab] = useState<Tab>('view')
  const [modal, setModal] = useState<'save' | 'discard' | null>(null)
  const [verified, setVerified] = useState(false)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<ApiError | null>(null)
  const [notice, setNotice] = useState<string | null>(null)

  const canEdit = useCan('editor')
  const changed = changedFields(chunk, draft)
  const textChanged = changed.includes('body')
  const problem = draftProblem(draft)
  const overLimit = failure?.code === 'over_token_limit'
  const conflict = failure?.code === 'version_conflict'
  const edit = (next: Draft) => { setDraft(next); setNotice(null); setFailure(null) }
  const close = () => (changed.length > 0 ? setModal('discard') : onClose())

  async function save() {
    setBusy(true)
    setFailure(null)
    try {
      const result = await patchChunk(chunk.chunk_id, {
        ...buildPatch(chunk, draft), ...(textChanged && { verified_against_source: verified }), ...(overLimit && { allow_over_limit: true }),
      })
      setChunk(result.chunk)
      setDraft(toDraft(result.chunk))
      setModal(null)
      setNotice(!result.changed ? 'Không có gì thay đổi.' : result.reembedded
        ? 'Đã lưu, tính lại vector và đồng bộ BM25.' : 'Đã lưu và đồng bộ BM25.')
      if (result.changed) onSaved(result)
    } catch (err) {
      // Bản nháp luôn được giữ; xung đột phiên bản thì phải tải bản mới trước khi lưu lại
      const error = err instanceof ApiError ? err : new ApiError(String(err))
      setFailure(error)
      if (error.code === 'version_conflict') setModal(null)
    } finally {
      setBusy(false)
    }
  }

  async function loadFresh() {
    setBusy(true)
    try {
      const fresh = await getChunk(chunk.chunk_id)
      setDraft(rebase(chunk, fresh, draft))
      setChunk(fresh)
      setVerified(false)
      setFailure(null)
      setNotice('Đã tải bản mới nhất. Các trường bạn đang sửa được giữ lại, hãy xem lại phần thay đổi trước khi lưu.')
    } catch (err) {
      setFailure(new ApiError(err instanceof Error ? err.message : String(err), null, 'version_conflict'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
      <Drawer title={chunk.citation} wide onClose={close}
        actions={canEdit && <Segmented label="Chế độ" value={tab} options={TABS} onChange={setTab} />}
        footer={(
          <>
            <span className={`muted ${css.status}`}>{problem ?? (changed.length ? `Đang sửa: ${changed.map((k) => FIELD_LABELS[k]).join(', ')}` : 'Chưa có thay đổi')}</span>
            <button type="button" className={ui.button} disabled={!changed.length} onClick={() => edit(toDraft(chunk))}>Hoàn tác</button>
            <GuardedButton need="editor" className={`${ui.button} ${ui.primary}`} disabled={!changed.length || problem !== null || conflict}
              onClick={() => { setVerified(false); setFailure(null); setModal('save') }}>Xem lại và lưu</GuardedButton>
          </>
        )}>
        <div className={css.head}><span className="mono">{chunk.chunk_id}</span><ChunkTags chunk={chunk} /></div>
        {notice && <Notice>{notice}</Notice>}
        {conflict && <Notice tone="warn">{failure.message} <button type="button" disabled={busy} onClick={loadFresh}>Tải bản mới, giữ bản nháp</button></Notice>}
        {tab === 'view' ? <MetaTab chunk={chunk} draft={draft} onEdit={edit} /> : <TextTab chunk={chunk} draft={draft} onEdit={edit} />}
      </Drawer>
      {modal === 'save' && (
        <ConfirmModal title="Lưu thay đổi chunk?" confirmLabel={overLimit ? 'Vẫn lưu' : 'Lưu'} wide={textChanged} busy={busy}
          busyLabel={textChanged ? 'Đang tính lại vector bge-m3 & đồng bộ BM25...' : 'Đang đồng bộ BM25...'}
          disabled={textChanged && !verified} error={failure?.message ?? null} onConfirm={save} onClose={() => setModal(null)}>
          <ul className={css.changes}>
            {changed.filter((k) => k !== 'body').map((k) => <li key={k}>{FIELD_LABELS[k]}: {show(toDraft(chunk), k)} thành <strong>{show(draft, k)}</strong></li>)}
          </ul>
          {textChanged && (
            <>
              <WordDiff before={splitText(chunk.text).body} after={draft.body} />
              <label className={css.check}><input type="checkbox" checked={verified} disabled={busy} onChange={(e) => setVerified(e.target.checked)} />
                Tôi đã đối chiếu nội dung mới với ảnh hoặc PDF gốc</label>
            </>
          )}
          <p className="muted">Bản cũ và bản mới được ghi vào nhật ký kiểm toán. Nạp lại dữ liệu bằng rag.ingest sẽ không ghi đè chunk này.</p>
        </ConfirmModal>
      )}
      {modal === 'discard' && (
        <ConfirmModal title="Bỏ các thay đổi chưa lưu?" confirmLabel="Bỏ thay đổi" danger busy={false} error={null} onConfirm={onClose} onClose={() => setModal(null)}>
          <p>Đang sửa: {changed.map((k) => FIELD_LABELS[k]).join(', ')}.</p>
        </ConfirmModal>
      )}
    </>
  )
}

interface TabProps { chunk: ChunkDetail; draft: Draft; onEdit: (d: Draft) => void }

function MetaTab({ chunk: c, draft: d, onEdit }: TabProps) {
  const locked = searchLocked(c, d)
  const canEdit = useCan('editor')
  const facts: [string, ReactNode][] = [
    ['Văn bản', c.doc_title], ['Loại nội dung', CONTENT_LABELS[c.loai_noi_dung ?? ''] ?? c.loai_noi_dung], ['Trang', c.page],
    ['Ngày ban hành', fmtDate(c.ngay_ban_hanh)], ['Ngày hiệu lực', fmtDate(c.effective_date)],
    ['Độ dài', `${fmtInt(c.n_chars)} ký tự, ${fmtInt(c.n_tokens)} token`],
    ['Cập nhật', `${fmtDateTime(c.updated_at)}${c.updated_by ? `, bởi ${c.updated_by}` : ''}`],
  ]
  return (
    <div className={css.meta}>
      <div>
        {c.ocr_noisy_table && <Notice tone="warn">Bảng trong chunk này bị nhiễu OCR, cần đối chiếu số liệu với bản PDF gốc.</Notice>}
        <SafeMarkdown text={c.text} keepBreaks />
      </div>
      <fieldset className={css.side} disabled={!canEdit}>
        <label className={css.check}><input type="checkbox" checked={d.searchable === true} disabled={locked}
          ref={(el) => { if (el) el.indeterminate = d.searchable === null }} onChange={(e) => onEdit({ ...d, searchable: e.target.checked })} />
          Cho phép tìm kiếm</label>
        {locked && <p className="muted">Mẫu biểu và điều khoản đã bị sửa đổi không được đưa vào tìm kiếm.</p>}
        {!c.document_active && <p className="muted">Văn bản đang tắt nên chunk vẫn ẩn. Lựa chọn này có hiệu lực khi bật lại văn bản.</p>}
        <label className={css.check}><input type="checkbox" checked={d.noisy} onChange={(e) => onEdit({ ...d, noisy: e.target.checked })} />Bảng OCR nhiễu</label>
        <label className={css.field}>Hiệu lực
          <select className={ui.input} value={d.hieuLuc} onChange={(e) => onEdit(setHieuLuc(d, e.target.value as HieuLuc))}>
            {Object.entries(HIEU_LUC_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
          </select>
        </label>
        {d.hieuLuc === 'bi_sua_doi' && (
          <label className={css.field}>Số hiệu văn bản sửa đổi
            <input className={ui.input} maxLength={100} value={d.amendedBy} onChange={(e) => onEdit({ ...d, amendedBy: e.target.value })} />
          </label>
        )}
        <label className={css.field}>Phạm vi áp dụng
          <input className={ui.input} maxLength={300} value={d.apDung} onChange={(e) => onEdit({ ...d, apDung: e.target.value })} />
        </label>
        <dl className={css.facts}>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v || NONE}</dd></div>)}</dl>
      </fieldset>
    </div>
  )
}

function TextTab({ chunk: c, draft: d, onEdit }: TabProps) {
  const { header, body } = splitText(c.text)
  const tokens = estimateTokens(c, d.body)
  return (
    <div className={css.editor}>
      <p className={css.locked}><span className="muted">Dòng tiêu đề, không sửa được</span>{header}</p>
      <div className={css.split}>
        <section>
          <h3>Nội dung (Markdown)</h3>
          <textarea className={css.textarea} aria-label="Nội dung chunk" spellCheck={false} maxLength={19_000} value={d.body}
            onChange={(e) => onEdit({ ...d, body: e.target.value })} />
        </section>
        <section><h3>Xem trước</h3><div className={css.preview}><SafeMarkdown text={d.body} keepBreaks /></div></section>
      </div>
      <p className={tokens !== null && tokens > c.max_tokens ? css.over : 'muted'}>
        {fmtInt(d.body.length)} ký tự, ước tính {fmtInt(tokens)} / {c.max_tokens} token. Số chính xác được đếm khi lưu.
      </p>
      {d.body !== body && <section><h3>Thay đổi so với bản đang lưu</h3><WordDiff before={body} after={d.body} /></section>}
    </div>
  )
}
