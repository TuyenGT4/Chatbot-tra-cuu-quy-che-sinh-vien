import { Fragment, useMemo, useState } from 'react'
import { fmtInt } from '../lib/format'
import { diffBlocks, type DiffRow } from '../lib/lineDiff'
import css from './LineDiff.module.css'

const SIGNS = { add: '+', del: '-', same: '' } as const
const SPOKEN = { add: 'Thêm: ', del: 'Bỏ: ', same: '' } as const

function Row({ row }: { row: DiffRow }) {
  const text = row.kind === 'add' ? <ins>{row.text}</ins> : row.kind === 'del' ? <del>{row.text}</del> : row.text
  return (
    <div className={`${css.row} ${css[row.kind] ?? ''}`}>
      <span className={css.no}>{row.before}</span>
      <span className={css.no}>{row.after}</span>
      <span className={css.sign} aria-hidden>{SIGNS[row.kind]}</span>
      <span className={css.text}><span className="sr-only">{SPOKEN[row.kind]}</span>{text}</span>
    </div>
  )
}

/** So theo dòng, thu gọn đoạn không đổi để thay đổi đầu tiên nằm ngay đầu khung. */
export function LineDiff({ before, after }: { before: string; after: string }) {
  const blocks = useMemo(() => diffBlocks(before, after), [before, after])
  const [opened, setOpened] = useState<readonly number[]>([]) // vị trí khối đang mở
  if (blocks.length === 0) return <p className="muted">Không có dòng nào thay đổi.</p>
  const toggle = (i: number) => setOpened(opened.includes(i) ? opened.filter((o) => o !== i) : [...opened, i])
  return (
    <div className={css.diff} role="group" aria-label="Khác biệt theo dòng">
      {blocks.map((block, i) => {
        const open = !block.hidden || opened.includes(i)
        return (
          <Fragment key={i}>
            {block.hidden && (
              <button type="button" className={css.fold} aria-expanded={open} onClick={() => toggle(i)}>
                {open ? `Thu gọn ${fmtInt(block.rows.length)} dòng không đổi` : `… ẩn ${fmtInt(block.rows.length)} dòng không đổi …`}</button>
            )}
            {open && block.rows.map((row) => <Row key={`${row.before}:${row.after}`} row={row} />)}
          </Fragment>
        )
      })}
    </div>
  )
}
