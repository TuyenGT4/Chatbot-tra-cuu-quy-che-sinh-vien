import { useState } from 'react'
import type { Preview } from '../../api/types'
import { ConfirmModal, Notice, Tag, type Tone } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { WordDiff } from '../../components/WordDiff'
import { fmtInt } from '../../lib/format'
import { GuardedButton } from '../../lib/role'
import css from './Ingestion.module.css'

type Group = 'added' | 'changed' | 'manual' | 'removed' | 'unchanged'
const GROUPS: { value: Group; label: string; tone?: Tone }[] = [
  { value: 'changed', label: 'Đổi nội dung', tone: 'unverified' }, { value: 'added', label: 'Thêm mới', tone: 'answered' },
  { value: 'removed', label: 'Bị bỏ', tone: 'error' }, { value: 'manual', label: 'Đã sửa tay', tone: 'info' }, { value: 'unchanged', label: 'Giữ nguyên' },
]
interface Item { id: string; citation: string; before: string | null; after: string | null; manual: boolean }

export function itemsOf(p: Preview, group: Group): Item[] {
  const chunks = p.chunks.map((c) => ({ change: c.change, item: { id: c.chunk_id, citation: c.citation, before: c.old_text, after: c.text, manual: c.manual_override } }))
  const removed = p.removed.map((r) => ({ id: r.chunk_id, citation: r.citation, before: r.text, after: null, manual: r.manual_override }))
  if (group === 'removed') return removed
  if (group === 'manual') return [...chunks.map((c) => c.item), ...removed].filter((i) => i.manual)
  return chunks.filter((c) => c.change === group).map((c) => c.item)
}

interface Props {
  preview: Preview
  busy: boolean
  error: string | null
  /** Bản xem trước không còn đúng với cơ sở dữ liệu: phải xem trước lại. */
  stale: boolean
  onBack: () => void
  onRefresh: () => void
  onSubmit: (overwrite: number | null) => void
}

export function DiffStep({ preview: p, busy, error, stale, onBack, onRefresh, onSubmit }: Props) {
  const counts = Object.fromEntries(GROUPS.map((g) => [g.value, itemsOf(p, g.value).length])) as Record<Group, number>
  const [group, setGroup] = useState<Group>(() => GROUPS.find((g) => counts[g.value] > 0)?.value ?? 'added')
  const [overwrite, setOverwrite] = useState(false)
  const [confirming, setConfirming] = useState(false)
  const manual = p.diff.manual_override
  return (
    <div className={css.stack}>
      {manual > 0 && (
        <div className={css.manual} role="group" aria-label="Chunk đã sửa tay">
          <strong>{fmtInt(manual)} chunk đã được sửa tay nằm trong phạm vi nạp</strong>
          <p>Mặc định giữ nguyên bản sửa tay.{p.diff.manual_removed > 0 && ` ${fmtInt(p.diff.manual_removed)} chunk trong số đó không còn trong bản mới: nội dung được giữ lại nhưng bị tắt tìm kiếm.`}</p>
          <label><input type="checkbox" checked={overwrite} onChange={(e) => setOverwrite(e.target.checked)} />Ghi đè cả {fmtInt(manual)} chunk đã sửa tay bằng bản mới</label>
        </div>
      )}
      <div className={css.groups} role="group" aria-label="Nhóm thay đổi">
        {GROUPS.map((g) => (
          <button key={g.value} type="button" className={`${ui.button} ${group === g.value ? ui.primary : ''}`} aria-pressed={group === g.value} onClick={() => setGroup(g.value)}>
            {g.label} <span className="mono">{fmtInt(counts[g.value])}</span></button>
        ))}
      </div>
      {counts[group] === 0 ? <p className={ui.empty}>Không có chunk nào trong nhóm này.</p> : (
        <div key={group} className={css.items}>{itemsOf(p, group).map((i) => <DiffItem key={i.id} item={i} group={group} />)}</div>
      )}
      {stale && <Notice tone="warn" >Dữ liệu đã đổi sau lúc xem trước. <button type="button" onClick={onRefresh}>Xem trước lại</button></Notice>}
      {error && !confirming && <Notice tone="bad">{error}</Notice>}
      <div className={css.actions}>
        <button type="button" className={ui.button} onClick={onBack}>Về danh sách chunk</button>
        <GuardedButton need="editor" className={`${ui.button} ${ui.primary}`} disabled={stale || busy} onClick={() => setConfirming(true)}>Nạp văn bản</GuardedButton>
      </div>
      {confirming && !stale && (
        <ConfirmModal title={`${p.document_exists ? 'Cập nhật' : 'Nạp mới'} ${p.doc_id}?`} confirmLabel="Tạo job nạp" danger={overwrite} busy={busy} error={error}
          onConfirm={() => onSubmit(overwrite ? manual : null)} onClose={() => setConfirming(false)}>
          <p>Thêm {fmtInt(p.diff.added)}, đổi {fmtInt(p.diff.changed)}, bỏ {fmtInt(p.diff.removed)}, giữ nguyên {fmtInt(p.diff.unchanged)} chunk.</p>
          {overwrite && <Notice tone="warn">{fmtInt(manual)} chunk đã sửa tay sẽ bị ghi đè hoặc xóa. Bản cũ chỉ còn trong Audit Log.</Notice>}
          <p className="muted">{p.document_active
            ? 'Văn bản đang bật, nên nội dung mới được dùng để trả lời ngay khi job xong.'
            : 'Văn bản ở trạng thái tắt sau khi nạp. Bật ở Kho văn bản khi đã kiểm tra xong.'}</p>
        </ConfirmModal>
      )}
    </div>
  )
}

/** Chỉ so từng từ khi mở ra: văn bản dài có hàng trăm chunk. */
function DiffItem({ item: i, group }: { item: Item; group: Group }) {
  const [open, setOpen] = useState(false)
  const tone = GROUPS.find((g) => g.value === group)?.tone
  return (
    <details className={css.item} onToggle={(e) => setOpen(e.currentTarget.open)}>
      <summary><strong>{i.citation}</strong><span className={`mono ${css.id}`}>{i.id}</span>
        {i.after === null && <Tag tone={tone}>Không còn trong bản mới</Tag>}{i.manual && group !== 'manual' && <Tag tone="info">Đã sửa tay</Tag>}</summary>
      {open && (i.before !== null && i.after !== null && i.before !== i.after
        ? <WordDiff before={i.before} after={i.after} /> : <div className={css.plain}>{i.after ?? i.before}</div>)}
    </details>
  )
}
