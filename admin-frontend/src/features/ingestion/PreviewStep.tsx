import { useState } from 'react'
import type { Preview, PreviewChunk } from '../../api/types'
import { SafeMarkdown } from '../../components/SafeMarkdown'
import { Drawer, Notice, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { CONTENT_LABELS, NONE, fmtInt } from '../../lib/format'
import css from './Ingestion.module.css'

function Flags({ chunk: c, maxTokens }: { chunk: PreviewChunk; maxTokens: number }) {
  return (
    <span className={css.tags}>
      <Tag tone={c.tim_kiem_mac_dinh ? 'answered' : undefined}>{c.tim_kiem_mac_dinh ? 'Tìm được' : 'Ẩn'}</Tag>
      {c.hieu_luc === 'bi_sua_doi' && <Tag tone="error">Bị sửa đổi</Tag>}
      {c.ocr_noisy_table && <Tag tone="unverified">Bảng OCR nhiễu</Tag>}
      {c.n_tokens > maxTokens && <Tag tone="error">Quá {maxTokens} token</Tag>}
      {c.manual_override && <Tag tone="info">Đã sửa tay</Tag>}
    </span>
  )
}

export function PreviewStep({ preview: p, onBack, onNext }: { preview: Preview; onBack: () => void; onNext: () => void }) {
  const [open, setOpen] = useState<PreviewChunk | null>(null)
  const { stats: s } = p
  const facts: [string, string][] = [
    ['Tổng số chunk', fmtInt(s.total)], ['Đưa vào tìm kiếm', fmtInt(s.searchable)],
    ['Token mỗi chunk (P50 / P95)', `${fmtInt(s.tokens.p50)} / ${fmtInt(s.tokens.p95)}`],
    ['Token nhỏ nhất / lớn nhất', `${fmtInt(s.tokens.min)} / ${fmtInt(s.tokens.max)}`], [`Chunk quá ${s.max_tokens} token`, fmtInt(s.over_limit)],
  ]
  return (
    <div className={css.stack}>
      <dl className={css.cards}>{facts.map(([k, v]) => <div key={k}><dt>{k}</dt><dd className="mono">{v}</dd></div>)}</dl>
      {p.warnings.length > 0 && <Notice tone="warn"><ul className={css.warnings}>{p.warnings.map((w) => <li key={w}>{w}</li>)}</ul></Notice>}
      {p.unplaced_count > 0 && (
        <details className={css.unplaced}>
          <summary>{fmtInt(p.unplaced_count)} dòng không nằm trong chunk nào</summary>
          <pre>{p.unplaced_lines.join('\n')}{p.unplaced_count > p.unplaced_lines.length && '\n…'}</pre>
        </details>
      )}
      <div className={`${ui.panel} ${css.scroll}`}>
        <table className={ui.table}>
          <thead><tr><th>Trích dẫn</th><th>Loại</th><th className={ui.num}>Trang</th><th className={ui.num}>Token</th><th>Trạng thái</th></tr></thead>
          <tbody>
            {p.chunks.map((c) => (
              <tr key={c.chunk_id} className={ui.rowLink} onClick={() => setOpen(c)}>
                <td><button type="button" className={ui.linkButton}><strong>{c.citation}</strong><span className={`mono ${css.id}`}>{c.chunk_id}</span></button></td>
                <td>{CONTENT_LABELS[c.loai_noi_dung] ?? c.loai_noi_dung}</td>
                <td className={ui.num}>{c.page || NONE}</td>
                <td className={ui.num}>{fmtInt(c.n_tokens)}</td>
                <td><Flags chunk={c} maxTokens={s.max_tokens} /></td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className={css.actions}>
        <button type="button" className={ui.button} onClick={onBack}>Sửa thông tin</button>
        <button type="button" className={`${ui.button} ${ui.primary}`} onClick={onNext}>Xem khác biệt</button>
      </div>
      {open && (
        <Drawer title={open.citation} onClose={() => setOpen(null)}>
          <div className={css.drawer}>
            <p className={`mono ${css.id}`}>{open.chunk_id}</p>
            <Flags chunk={open} maxTokens={s.max_tokens} />
            <SafeMarkdown text={open.text} keepBreaks />
          </div>
        </Drawer>
      )}
    </div>
  )
}
