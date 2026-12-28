import type { FormEvent } from 'react'
import type { AdminDocument, HieuLuc, StartPart } from '../../api/types'
import { Notice, Segmented } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { HIEU_LUC_LABELS } from '../../lib/format'
import { GuardedButton, useCan } from '../../lib/role'
import css from './Ingestion.module.css'
import { ACCEPT, formProblem, pickDocument, type MetaForm } from './meta'

const INPUTS: { value: MetaForm['input']; label: string }[] = [{ value: 'file', label: 'Tải file lên' }, { value: 'text', label: 'Dán nội dung' }]
const START_PARTS: Record<StartPart, string> = {
  auto: 'Tự nhận biết', decision: 'Có phần Quyết định ban hành ở đầu', body: 'Bắt đầu ngay bằng nội dung quy chế',
}

interface Props {
  form: MetaForm
  documents: AdminDocument[] | null
  busy: boolean
  error: string | null
  onChange: (form: MetaForm) => void
  onSubmit: () => void
}

export function MetaStep({ form: f, documents, busy, error, onChange, onSubmit }: Props) {
  const canEdit = useCan('editor')
  const problem = formProblem(f, documents?.map((d) => d.doc_id) ?? [])
  const set = (patch: Partial<MetaForm>) => onChange({ ...f, ...patch })
  const field = (key: 'so_hieu' | 'doc_title' | 'ap_dung' | 'chu_de' | 'doi_tuong', label: string, maxLength: number) => (
    <label className={css.field}>{label}
      <input className={ui.input} maxLength={maxLength} value={f[key]} onChange={(e) => set({ [key]: e.target.value })} />
    </label>
  )
  const date = (key: 'ngay_ban_hanh' | 'effective_date', label: string) => (
    <label className={css.field}>{label}<input className={ui.input} type="date" value={f[key]} onChange={(e) => set({ [key]: e.target.value })} /></label>
  )
  function submit(e: FormEvent) {
    e.preventDefault()
    if (canEdit && !problem && !busy) onSubmit()
  }
  return (
    <form className={`${ui.panel} ${ui.panelBody} ${css.stack}`} onSubmit={submit}>
      <fieldset className={`${css.stack} ${css.fields}`} disabled={!canEdit}>
        <div className={css.grid}>
          <label className={`${css.field} ${css.full}`}>Nạp vào
            <select className={ui.input} value={f.existing} onChange={(e) => onChange(pickDocument(f, documents?.find((d) => d.doc_id === e.target.value)))}>
              <option value="">Văn bản mới</option>
              {documents?.map((d) => <option key={d.doc_id} value={d.doc_id}>Cập nhật {d.so_hieu ?? d.doc_id}: {d.doc_title}</option>)}
            </select>
          </label>
          <label className={css.field}>Mã văn bản
            <input className={`${ui.input} mono`} placeholder="vi_du_2026_ten_ngan" maxLength={80} value={f.doc_id} disabled={f.existing !== ''}
              onChange={(e) => set({ doc_id: e.target.value })} />
          </label>
          {field('so_hieu', 'Số hiệu', 60)}
          <div className={css.full}>{field('doc_title', 'Tên văn bản', 400)}</div>
          {date('ngay_ban_hanh', 'Ngày ban hành')}
          {date('effective_date', 'Ngày hiệu lực')}
          {field('ap_dung', 'Phạm vi áp dụng', 300)}
          {field('doi_tuong', 'Đối tượng', 200)}
          {field('chu_de', 'Chủ đề', 100)}
          <label className={css.field}>Phần đầu của file
            <select className={ui.input} value={f.start_part} onChange={(e) => set({ start_part: e.target.value as StartPart })}>
              {Object.entries(START_PARTS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          <label className={css.field}>Hiệu lực
            <select className={ui.input} value={f.hieu_luc} onChange={(e) => set({ hieu_luc: e.target.value as HieuLuc })}>
              {Object.entries(HIEU_LUC_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            </select>
          </label>
          {f.hieu_luc === 'bi_sua_doi' && (
            <label className={css.field}>Số hiệu văn bản sửa đổi
              <input className={ui.input} maxLength={100} value={f.bi_sua_doi_boi} onChange={(e) => set({ bi_sua_doi_boi: e.target.value })} />
            </label>
          )}
        </div>
        <div className={css.source}>
          <Segmented label="Nguồn nội dung" value={f.input} options={INPUTS} onChange={(input) => set({ input })} />
          {f.input === 'file' ? (
            <>
              <input type="file" accept={ACCEPT} aria-label="File văn bản" onChange={(e) => set({ file: e.target.files?.[0] ?? null })} />
              {f.file && <span className="mono">{f.file.name}</span>}
            </>
          ) : <textarea className={css.paste} aria-label="Nội dung văn bản" spellCheck={false} value={f.text} onChange={(e) => set({ text: e.target.value })} />}
          <p className="muted">PDF có lớp chữ tối đa 15 MB, hoặc TXT, MD tối đa 2 MB. PDF quét ảnh cần OCR trước.</p>
        </div>
      </fieldset>
      {error && <Notice tone="bad">{error}</Notice>}
      <div className={css.actions}>
        <span className="muted">{canEdit && (problem ?? 'Bước tiếp theo chỉ cắt thử, chưa ghi vào cơ sở dữ liệu.')}</span>
        <GuardedButton need="editor" type="submit" className={`${ui.button} ${ui.primary}`} disabled={problem !== null || busy}>
          {busy ? 'Đang cắt thử…' : 'Xem trước chunk'}</GuardedButton>
      </div>
    </form>
  )
}
