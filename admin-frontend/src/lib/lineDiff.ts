import { diffLines } from 'diff'

export const CONTEXT_LINES = 2
/** Gộp một dòng lẻ không tiết kiệm được chỗ nào, vì dòng "ẩn N dòng" cũng chiếm một dòng. */
const MIN_HIDDEN = 2

export interface DiffRow {
  kind: 'same' | 'add' | 'del'
  text: string
  /** Số dòng ở bản cũ và bản mới, null khi dòng không có ở bản đó. */
  before: number | null
  after: number | null
}
/** `hidden`: đoạn không đổi nằm xa mọi thay đổi, mặc định thu gọn. */
export interface DiffBlock { hidden: boolean; rows: DiffRow[] }

/** Thêm xuống dòng ở cuối để dòng cuối không bị coi là đổi chỉ vì có thêm dòng sau nó. */
const toLines = (text: string): string => (text === '' ? '' : `${text.replace(/\r\n/g, '\n')}\n`)

export function diffRows(before: string, after: string): DiffRow[] {
  let left = 0
  let right = 0
  return diffLines(toLines(before), toLines(after)).flatMap((part) =>
    part.value.split('\n').slice(0, -1).map((text): DiffRow => {
      if (part.added) return { kind: 'add', text, before: null, after: ++right }
      if (part.removed) return { kind: 'del', text, before: ++left, after: null }
      return { kind: 'same', text, before: ++left, after: ++right }
    }))
}

/** Gom dòng thành khối; đoạn không đổi chỉ giữ `context` dòng sát mỗi thay đổi. Không có thay đổi thì trả về rỗng. */
export function diffBlocks(before: string, after: string, context = CONTEXT_LINES): DiffBlock[] {
  const rows = diffRows(before, after)
  const changed = rows.flatMap((row, i) => (row.kind === 'same' ? [] : [i]))
  if (changed.length === 0) return []
  const near = new Set(changed.flatMap((i) => Array.from({ length: 2 * context + 1 }, (_, k) => i - context + k)))

  const blocks: DiffBlock[] = []
  for (let start = 0; start < rows.length;) {
    let end = start + 1
    while (end < rows.length && near.has(end) === near.has(start)) end++
    const hidden = !near.has(start) && end - start >= MIN_HIDDEN
    const last = blocks.at(-1)
    if (last && !last.hidden && !hidden) last.rows.push(...rows.slice(start, end))
    else blocks.push({ hidden, rows: rows.slice(start, end) })
    start = end
  }
  return blocks
}
