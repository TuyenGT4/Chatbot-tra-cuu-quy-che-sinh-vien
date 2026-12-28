import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import type { ChunkDetail } from './api/types'
import { ChunkEditor } from './features/chunks/ChunkEditor'
import { Chunks } from './features/chunks/Chunks'
import { buildPatch, changedFields, draftProblem, estimateTokens, rebase, searchLocked, setHieuLuc, toDraft } from './features/chunks/draft'
import { AuditDrawer, changedKeys } from './features/ops/AuditLog'
import { EvalReports } from './features/ops/EvalReports'
import { SessionCleanup } from './features/ops/SessionCleanup'
import { TraceDrawer } from './features/traces/TraceDrawer'
import { formatGolden, mergeChunkIds } from './lib/golden'
import { parseRoute } from './lib/route'
import { mockFetch, mockTrace } from './test/mock'

const chunk = (over: Partial<ChunkDetail> = {}): ChunkDetail => ({
  chunk_id: 'mock_doc#1', doc_id: 'mock_doc', so_hieu: '901/QĐ-MOCK', article: null, article_title: null, khoan: null, part_label: null,
  page: '1', citation: '[901/QĐ-MOCK - Điều 1]', loai_noi_dung: 'noi_dung', n_chars: 11, n_tokens: 10, hieu_luc: 'con_hieu_luc',
  tim_kiem_mac_dinh: true, ocr_noisy_table: false, manual_override: false, document_active: true, updated_at: '2026-01-01T00:00:00.123456Z',
  updated_by: null, doc_title: '[MOCK]', bi_sua_doi_boi: null, ngay_ban_hanh: null, effective_date: null, ap_dung: null, chuong: null,
  muc: null, ocr_corrected: false, ocr_fixes: 0, text: '[MOCK] tiêu đề\n[MOCK] thân', search_choice: true, max_tokens: 480, ...over,
})
const bodyOf = (call: [string, RequestInit?]) => JSON.parse(String(call[1]?.body))

describe('bản nháp chunk', () => {
  it('chưa sửa thì không có trường nào đổi; chỉ gửi trường đã đổi', () => {
    const c = chunk()
    expect(changedFields(c, toDraft(c))).toEqual([])
    expect(buildPatch(c, { ...toDraft(c), noisy: true })).toEqual({ updated_at: c.updated_at, ocr_noisy_table: true })
    expect(buildPatch(c, { ...toDraft(c), body: 'mới' }).text).toBe('[MOCK] tiêu đề\nmới')
  })
  it('chuyển sang bị sửa đổi thì tắt tìm kiếm và bắt buộc số hiệu', () => {
    const c = chunk()
    const d = setHieuLuc(toDraft(c), 'bi_sua_doi')
    expect([d.searchable, searchLocked(c, d), draftProblem(d)]).toEqual([false, true, 'Cần ghi số hiệu văn bản sửa đổi.'])
    expect(draftProblem({ ...d, amendedBy: '902/QĐ-MOCK' })).toBeNull()
    expect(setHieuLuc({ ...d, amendedBy: 'x' }, 'con_hieu_luc').amendedBy).toBe('')
  })
  it('văn bản đang tắt: dùng lựa chọn khi bật lại, không dùng cờ FALSE hiện tại', () => {
    const c = chunk({ document_active: false, tim_kiem_mac_dinh: false, search_choice: true })
    expect(buildPatch(c, { ...toDraft(c), apDung: '[MOCK]' })).not.toHaveProperty('tim_kiem_mac_dinh')
    expect(draftProblem(toDraft(chunk({ search_choice: null })))).toMatch(/Cần chọn/)
  })
  it('gộp bản nháp vào bản mới của máy chủ', () => {
    const old = chunk()
    const fresh = chunk({ ap_dung: '[MOCK] người khác sửa', updated_at: 'mới' })
    const d = rebase(old, fresh, { ...toDraft(old), body: 'nháp' })
    expect([d.body, d.apDung]).toEqual(['nháp', '[MOCK] người khác sửa'])
    expect(buildPatch(fresh, d)).toEqual({ updated_at: 'mới', text: '[MOCK] tiêu đề\nnháp' })
  })
  it('ước tính token theo tỉ lệ của chính chunk', () => {
    const c = chunk()
    expect(estimateTokens(c, toDraft(c).body)).toBe(10)
    expect(estimateTokens(chunk({ n_tokens: null }), 'x')).toBeNull()
  })
})

describe('ChunkEditor', () => {
  const openSave = (text: string) => {
    fireEvent.click(screen.getByRole('button', { name: 'Sửa nội dung' }))
    fireEvent.change(screen.getByLabelText('Nội dung chunk'), { target: { value: text } })
    fireEvent.click(screen.getByRole('button', { name: 'Xem lại và lưu' }))
    return within(screen.getByRole('dialog', { name: 'Lưu thay đổi chunk?' }))
  }

  it('phải xác nhận đã đối chiếu mới lưu được; vượt trần thì hỏi lại; mã hóa # trong URL', async () => {
    let over = true
    const fetch = mockFetch(() => over
      ? { status: 422, body: { detail: { code: 'over_token_limit', message: '[MOCK] vượt trần', n_tokens: 500, max_tokens: 480 } } }
      : { body: { chunk: chunk({ text: '[MOCK] tiêu đề\nmới', manual_override: true }), changed: true, reembedded: true, bm25_last_synced_at: 't', bm25_chunk_count: 3 } })
    const onSaved = vi.fn()
    render(<ChunkEditor initial={chunk()} onClose={vi.fn()} onSaved={onSaved} />)
    const dialog = openSave('mới')
    const save = dialog.getByRole<HTMLButtonElement>('button', { name: 'Lưu' })
    expect(save.disabled).toBe(true)
    fireEvent.click(dialog.getByRole('checkbox'))
    fireEvent.click(save)
    expect(dialog.getByRole('button', { name: 'Đang tính lại vector bge-m3 & đồng bộ BM25...' })).toBeTruthy()
    expect(await dialog.findByText('[MOCK] vượt trần')).toBeTruthy()
    over = false
    fireEvent.click(dialog.getByRole('button', { name: 'Vẫn lưu' }))
    expect(await screen.findByText(/Đã lưu, tính lại vector/)).toBeTruthy()
    expect(fetch.mock.calls[0][0]).toBe('/api/admin/chunks/mock_doc%231')
    expect(bodyOf(fetch.mock.calls[0])).toEqual({ updated_at: chunk().updated_at, text: '[MOCK] tiêu đề\nmới', verified_against_source: true })
    expect(bodyOf(fetch.mock.calls[1]).allow_over_limit).toBe(true)
    expect(onSaved).toHaveBeenCalledOnce()
    expect(screen.getByText('Đã sửa tay')).toBeTruthy()
  })
  it('hết giờ (504) giữ bản nháp trong hộp xác nhận', async () => {
    mockFetch(() => ({ status: 504, body: { detail: { code: 'reembed_timeout', message: '[MOCK] quá giờ' } } }))
    render(<ChunkEditor initial={chunk()} onClose={vi.fn()} onSaved={vi.fn()} />)
    const dialog = openSave('nháp')
    fireEvent.click(dialog.getByRole('checkbox'))
    fireEvent.click(dialog.getByRole('button', { name: 'Lưu' }))
    expect(await dialog.findByText('[MOCK] quá giờ')).toBeTruthy()
    expect(screen.getByLabelText<HTMLTextAreaElement>('Nội dung chunk').value).toBe('nháp')
  })
  it('xung đột phiên bản: tải bản mới và giữ bản nháp', async () => {
    mockFetch((_, init) => init.method === 'PATCH'
      ? { status: 409, body: { detail: { code: 'version_conflict', message: '[MOCK] đã đổi' } } } : { body: chunk({ updated_at: 'mới' }) })
    render(<ChunkEditor initial={chunk()} onClose={vi.fn()} onSaved={vi.fn()} />)
    const dialog = openSave('nháp')
    fireEvent.click(dialog.getByRole('checkbox'))
    fireEvent.click(dialog.getByRole('button', { name: 'Lưu' }))
    fireEvent.click(await screen.findByRole('button', { name: /giữ bản nháp/ }))
    expect(await screen.findByText(/Đã tải bản mới nhất/)).toBeTruthy()
    expect(screen.getByLabelText<HTMLTextAreaElement>('Nội dung chunk').value).toBe('nháp')
  })
  it('đóng khi còn bản nháp thì hỏi lại', () => {
    const onClose = vi.fn()
    render(<ChunkEditor initial={chunk()} onClose={onClose} onSaved={vi.fn()} />)
    fireEvent.click(screen.getByLabelText('Bảng OCR nhiễu'))
    fireEvent.click(screen.getByRole('button', { name: 'Đóng' }))
    expect(onClose).not.toHaveBeenCalled()
    fireEvent.click(screen.getByRole('button', { name: 'Bỏ thay đổi' }))
    expect(onClose).toHaveBeenCalledOnce()
  })
  it('xem trước bảng GFM, không chạy HTML thô', () => {
    const { container } = render(<ChunkEditor initial={chunk({ text: 'h\n| a | b |\n|---|---|\n| 1 | 2 |\n\n<script>x</script>' })} onClose={vi.fn()} onSaved={vi.fn()} />)
    expect(container.querySelectorAll('td')).toHaveLength(2)
    expect(container.querySelector('script')).toBeNull()
  })
})

describe('Chunk Inspector', () => {
  it('lọc theo văn bản và nhóm, hiện số lượng từ API', async () => {
    const fetch = mockFetch((path) => path.startsWith('/api/admin/chunks')
      ? { body: { rows: [chunk()], total: 1, counts: { all: 9, searchable: 6, noisy: 2, amended: 1, manual: 0 } } } : { body: [] })
    render(<Chunks docId="mock_doc" onSynced={vi.fn()} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Bảng OCR nhiễu 2' }))
    const last = () => new URL(fetch.mock.calls.filter(([p]) => p.startsWith('/api/admin/chunks')).at(-1)![0], 'http://x').searchParams
    await waitFor(() => expect(Object.fromEntries(last())).toEqual({ limit: '50', offset: '0', doc_id: 'mock_doc', ocr_noisy_table: 'true' }))
  })
  it('đường dẫn mở sẵn một văn bản', () => {
    expect(parseRoute('#/chunks/mock_doc')).toEqual({ page: 'chunks', traceId: null, docId: 'mock_doc' })
    expect(parseRoute('#/ops').page).toBe('ops')
  })
})

describe('Golden Set', () => {
  it('định dạng JSON giữ thứ tự trường; gộp mã chunk', () => {
    const item = { id: 'msg-7', question: '[MOCK]', verified: false }
    expect(formatGolden([item])).toBe('{\n  "id": "msg-7",\n  "question": "[MOCK]",\n  "verified": false\n}')
    expect(JSON.parse(formatGolden([item, item]))).toHaveLength(2)
    expect(mergeChunkIds(['a#1'], ' b#2, a#1\nc#3 ')).toEqual(['a#1', 'b#2', 'c#3'])
  })
  it('không tick sẵn chunk; ngoài phạm vi gửi danh sách rỗng', async () => {
    const fetch = mockFetch((path) => path.endsWith('export-golden')
      ? { body: { items: [{ id: 'msg-7', verified: false }], warnings: ['[MOCK] đang ẩn'] } } : { body: mockTrace() })
    render(<TraceDrawer id={7} onClose={vi.fn()} onPlayground={vi.fn()} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Xuất mẫu Golden Set' }))
    const dialog = within(screen.getByRole('dialog', { name: 'Xuất mẫu Golden Set' }))
    const create = dialog.getByRole<HTMLButtonElement>('button', { name: 'Tạo mẫu' })
    expect(create.disabled).toBe(true)
    fireEvent.click(dialog.getByRole('checkbox'))
    fireEvent.click(create)
    expect((await dialog.findByLabelText('Mẫu JSON')).textContent).toContain('"id": "msg-7"')
    expect(dialog.getByText('[MOCK] đang ẩn')).toBeTruthy()
    const sent = () => bodyOf(fetch.mock.calls.filter(([p]) => p.endsWith('export-golden')).at(-1)!)
    expect(sent()).toEqual({ message_id: 7, expected_chunk_ids: ['mock_doc#1'], category: 'dieu_khoan_le', notes: null })
    fireEvent.change(dialog.getByLabelText('Nhóm câu hỏi'), { target: { value: 'ngoai_pham_vi' } })
    expect(dialog.queryByLabelText('Mẫu JSON')).toBeNull()
    fireEvent.click(create)
    await waitFor(() => expect(sent().expected_chunk_ids).toEqual([]))
  })
})

describe('Dọn phiên', () => {
  const start = (sessions: number, conflict = false) => {
    const fetch = mockFetch((path, init) => {
      if (path.endsWith('/stats')) return { body: { total_sessions: 24, total_messages: 80, older_than_30_days: 0, older_than_90_days: 0, near_limit: 0, near_limit_from: 180, message_limit: 200, oldest_active_at: null } }
      const body = JSON.parse(String(init.body))
      if (!body.dry_run && conflict) return { status: 409, body: { detail: '[MOCK] số phiên đã đổi' } }
      return { body: { dry_run: body.dry_run, older_than_days: body.older_than_days, sessions, messages: 12 } }
    })
    render(<SessionCleanup />)
    return () => fetch.mock.calls.filter(([p]) => p.endsWith('/cleanup')).map(bodyOf)
  }
  const removeButton = () => screen.getByRole<HTMLButtonElement>('button', { name: /^Xóa \d* ?phiên/ })

  it('khóa nút xóa cho tới khi chạy thử, khóa lại khi đổi số ngày', async () => {
    const calls = start(3)
    expect(removeButton().disabled).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Chạy thử' }))
    expect(await screen.findByText(/sẽ xóa 3 phiên và 12 tin nhắn/)).toBeTruthy()
    expect(removeButton().disabled).toBe(false)
    fireEvent.change(screen.getByLabelText('Số ngày'), { target: { value: '30' } })
    expect(removeButton().disabled).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Chạy thử' }))
    await screen.findByText(/sẽ xóa 3 phiên/)
    fireEvent.click(removeButton())
    expect(calls().every((c) => c.dry_run)).toBe(true)
    fireEvent.click(screen.getByRole('button', { name: 'Xóa vĩnh viễn' }))
    expect(await screen.findByText('Đã xóa 3 phiên và 12 tin nhắn.')).toBeTruthy()
    expect(calls().at(-1)).toEqual({ older_than_days: 30, dry_run: false, expected_sessions: 3 })
    expect(removeButton().disabled).toBe(true)
  })
  it('không có phiên nào thì vẫn khóa; số liệu đổi (409) thì phải chạy thử lại', async () => {
    start(0)
    fireEvent.click(screen.getByRole('button', { name: 'Chạy thử' }))
    await screen.findByText(/Không có phiên nào/)
    expect(removeButton().disabled).toBe(true)
  })
  it('409 khóa lại nút xóa', async () => {
    start(3, true)
    fireEvent.click(screen.getByRole('button', { name: 'Chạy thử' }))
    await screen.findByText(/sẽ xóa 3 phiên/)
    fireEvent.click(removeButton())
    fireEvent.click(screen.getByRole('button', { name: 'Xóa vĩnh viễn' }))
    expect(await screen.findByText('[MOCK] số phiên đã đổi')).toBeTruthy()
    expect(removeButton().disabled).toBe(true)
  })
})

describe('Audit Log và báo cáo', () => {
  it('chỉ hiện trường đã đổi, tô phần thêm và phần bỏ', () => {
    const before = { content: 'a b', n_tokens: 2, doc_id: 'd', updated_at: '1' }
    const after = { content: 'a c', n_tokens: 2, doc_id: 'd', updated_at: '2', verified_against_source: true }
    expect(changedKeys(before, after)).toEqual(['content', 'verified_against_source'])
    expect(changedKeys(null, null)).toEqual([])
    const { container } = render(<AuditDrawer onClose={vi.fn()} row={{
      id: 1, created_at: '2026-01-01T00:00:00Z', admin_username: 'admin', action: 'chunk.update', target_type: 'chunk', target_id: 'mock_doc#1',
      ip_address: null, before_json: before, after_json: after,
    }} />)
    expect([container.querySelector('del')?.textContent, container.querySelector('ins')?.textContent]).toEqual(['b', 'c'])
  })
  it('thiếu docs/eval thì hiện cảnh báo, không lỗi', async () => {
    mockFetch(() => ({ body: { available: false, warning: '[MOCK] không có thư mục', reports: [] } }))
    render(<EvalReports />)
    expect(await screen.findByText('[MOCK] không có thư mục')).toBeTruthy()
    expect(screen.queryByRole('alert')).toBeNull()
  })
})
