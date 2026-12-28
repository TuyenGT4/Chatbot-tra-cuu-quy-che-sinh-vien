import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { LineDiff } from './components/LineDiff'
import { CONTEXT_LINES, diffBlocks } from './lib/lineDiff'

const lines = (n: number) => Array.from({ length: n }, (_, i) => `[MOCK] dòng ${i + 1}`)
const text = (n: number, edit: Record<number, string> = {}) => lines(n).map((l, i) => edit[i + 1] ?? l).join('\n')
/** `~N` là khối thu gọn N dòng, còn lại là dấu và số dòng cũ/mới. */
const shape = (before: string, after: string) => diffBlocks(before, after).flatMap((b) =>
  b.hidden ? [`~${b.rows.length}`] : b.rows.map((r) => `${{ add: '+', del: '-', same: '=' }[r.kind]}${r.before ?? ''}/${r.after ?? ''}`))

describe('gom dòng LineDiff', () => {
  it('không có thay đổi thì không có khối nào', () => {
    expect(diffBlocks(text(50), text(50))).toEqual([])
    expect(diffBlocks('', '')).toEqual([])
    expect(diffBlocks('a\r\nb', 'a\nb')).toEqual([])
  })
  it('thêm dòng ở cuối văn bản dài: dòng cuối cũ không bị coi là đổi', () => {
    expect(shape(text(60), `${text(60)}\nmới`)).toEqual(['~58', '=59/59', '=60/60', '+/61'])
  })
  it('sửa ở đầu và ở giữa: mỗi thay đổi giữ ngữ cảnh hai phía', () => {
    expect(shape(text(40), text(40, { 1: 'x', 20: 'y' }))).toEqual([
      '-1/', '+/1', '=2/2', '=3/3', '~14', '=18/18', '=19/19', '-20/', '+/20', '=21/21', '=22/22', '~18'])
  })
  it('hai thay đổi gần nhau thì không gộp; một dòng lẻ cũng để nguyên', () => {
    expect(diffBlocks(text(10), text(10, { 3: 'x', 8: 'y' }))).toHaveLength(1)
    expect(diffBlocks(text(10), text(10, { 3: 'x', 8: 'y' }), 1).map((b) => b.hidden)).toEqual([false, true, false])
    expect(shape(text(4), text(4, { 4: 'x' }))[0]).toBe('=1/1')
  })
  it('từ rỗng, về rỗng, và giữ đủ mọi dòng', () => {
    expect(shape('', 'a\nb')).toEqual(['+/1', '+/2'])
    expect(shape('a\nb', '')).toEqual(['-1/', '-2/'])
    const rows = diffBlocks(text(30), text(30, { 15: 'x\nz' })).flatMap((b) => b.rows)
    expect(rows.filter((r) => r.kind !== 'add').map((r) => r.text).join('\n')).toBe(text(30))
    expect(rows.filter((r) => r.kind !== 'del').map((r) => r.text).join('\n')).toBe(text(30, { 15: 'x\nz' }))
  })
})

describe('LineDiff', () => {
  it('thay đổi cuối văn bản dài nằm ngay sau dòng thu gọn; bấm để mở và gọn lại', () => {
    const { container } = render(<LineDiff before={text(60)} after={text(60, { 60: '[MOCK] cuối mới' })} />)
    const frame = screen.getByRole('group', { name: 'Khác biệt theo dòng' })
    expect([...frame.children].findIndex((c) => c.querySelector('del'))).toBe(1 + CONTEXT_LINES)
    expect(container.querySelector('ins')?.textContent).toBe('[MOCK] cuối mới')
    expect(screen.queryByText('[MOCK] dòng 1')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: '… ẩn 57 dòng không đổi …' }))
    expect(screen.getByText('[MOCK] dòng 1')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Thu gọn 57 dòng không đổi' }))
    expect(screen.queryByText('[MOCK] dòng 1')).toBeNull()
  })
  it('không có thay đổi thì nói rõ', () => {
    render(<LineDiff before="a" after="a" />)
    expect(screen.getByText('Không có dòng nào thay đổi.')).toBeTruthy()
  })
})
