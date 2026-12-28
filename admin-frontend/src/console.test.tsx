import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { useState, type ReactNode } from 'react'
import { describe, expect, it, vi } from 'vitest'
import { App } from './App'
import type { Job, Preview, PreviewChunk, Prompts, Role, User } from './api/types'
import { ChunkEditor } from './features/chunks/ChunkEditor'
import { Documents } from './features/documents/Documents'
import { Ingestion } from './features/ingestion/Ingestion'
import { JobView } from './features/ingestion/Jobs'
import { EMPTY_FORM, formProblem, pickDocument, toSource, type MetaForm } from './features/ingestion/meta'
import { Ops } from './features/ops/Ops'
import { Playground } from './features/playground/Playground'
import { PromptOps, type Drafts } from './features/prompts/PromptOps'
import { checkRules } from './features/prompts/rules'
import { TraceDrawer } from './features/traces/TraceDrawer'
import { RoleContext, allows } from './lib/role'
import { parseRoute } from './lib/route'
import { mockDoc, mockFetch, mockOverview, mockTrace, type Reply } from './test/mock'

const JOB_ID = '00000000-0000-4000-8000-000000000001'
const HASH = 'a'.repeat(64)
const ROLES: Role[] = ['viewer', 'editor', 'super_admin']
const button = (name: string | RegExp) => screen.getByRole<HTMLButtonElement>('button', { name })
const formOf = (call: [string, RequestInit?]) => call[1]?.body as FormData

const chunkOf = (n: number, over: Partial<PreviewChunk> = {}): PreviewChunk => ({
  chunk_id: `mock_doc#${n}`, change: 'unchanged', citation: `[901/QĐ-MOCK - Điều ${n}]`, article: `Điều ${n}`, article_title: null, khoan: null,
  loai_noi_dung: 'noi_dung', hieu_luc: 'con_hieu_luc', bi_sua_doi_boi: null, tim_kiem_mac_dinh: true, ocr_noisy_table: false, page: null,
  n_tokens: 10, text: `[MOCK] nội dung ${n}`, old_text: `[MOCK] nội dung ${n}`, manual_override: false, ...over,
})
const previewOf = (over: Partial<Preview> = {}): Preview => ({
  digest: HASH, doc_id: 'mock_doc', document_exists: true, document_active: true, start_part: 'body',
  stats: { total: 4, searchable: 4, over_limit: 0, max_tokens: 480, tokens: { min: 5, p50: 10, p95: 12, max: 12 } },
  diff: { added: 1, changed: 1, unchanged: 1, kept_manual: 1, removed: 1, manual_removed: 1, manual_override: 2 },
  warnings: ['[MOCK] cảnh báo'], unplaced_lines: ['[MOCK] dòng lạc'], unplaced_count: 1,
  chunks: [
    chunkOf(1), chunkOf(2, { change: 'changed', old_text: '[MOCK] cũ', text: '[MOCK] mới' }), chunkOf(3, { change: 'added', old_text: null }),
    chunkOf(4, { change: 'kept_manual', manual_override: true }),
  ],
  removed: [{ chunk_id: 'mock_doc#5', citation: '[901/QĐ-MOCK - Điều 5]', text: '[MOCK] bỏ', manual_override: true }], ...over,
})
const jobOf = (over: Partial<Job> = {}): Job => ({
  job_id: JOB_ID, doc_id: 'mock_doc', status: 'queued', progress_current: 0, progress_total: 4, cancel_requested: false, summary: { so_hieu: '901/QĐ-MOCK' },
  result: null, error_message: null, created_by: 'mock', created_at: '2026-01-01T00:00:00Z', started_at: null, finished_at: null, ...over,
})

describe('thông tin văn bản nạp', () => {
  const ok: MetaForm = { ...EMPTY_FORM, doc_id: 'mock_moi', so_hieu: '905/QĐ-MOCK', doc_title: 'MOCK', input: 'text', text: 'Điều 1. MOCK' }
  it('chặn mã sai, mã trùng, số hiệu sai, thiếu nguồn, file quá lớn', () => {
    expect(formProblem(ok, [])).toBeNull()
    expect(formProblem({ ...ok, doc_id: 'Có Dấu' }, [])).toMatch(/Mã văn bản chỉ gồm/)
    expect(formProblem(ok, ['mock_moi'])).toMatch(/đã có/)
    expect(formProblem({ ...ok, so_hieu: 'không số' }, [])).toMatch(/Số hiệu/)
    expect(formProblem({ ...ok, hieu_luc: 'bi_sua_doi' }, [])).toMatch(/văn bản sửa đổi/)
    expect(formProblem({ ...ok, input: 'file' }, [])).toMatch(/chọn file/)
    const big = new File(['x'], 'mock.pdf')
    Object.defineProperty(big, 'size', { value: 16 * 1024 * 1024 })
    expect(formProblem({ ...ok, input: 'file', file: big }, [])).toMatch(/15 MB/)
  })
  it('chỉ gửi ô có giá trị; chọn văn bản có sẵn thì điền thông tin', () => {
    expect(toSource(ok)!.meta).toEqual({ doc_id: 'mock_moi', so_hieu: '905/QĐ-MOCK', doc_title: 'MOCK', hieu_luc: 'con_hieu_luc', start_part: 'auto' })
    const picked = pickDocument(ok, mockDoc())
    expect([picked.existing, picked.so_hieu, picked.effective_date, picked.text]).toEqual(['mock_doc', '901/QĐ-MOCK', '2026-01-02', ok.text])
  })
})

describe('Wizard nạp văn bản', () => {
  const start = (create: () => Reply = () => ({ status: 202, body: jobOf() }), preview = previewOf()) => {
    const fetch = mockFetch((path) => {
      if (path.endsWith('/preview')) return { body: preview }
      if (path.endsWith('/ingestion/jobs')) return create()
      return { body: [mockDoc({ doc_title: 'MOCK văn bản' })] }
    })
    render(<Ingestion onDone={vi.fn()} />)
    return (suffix: string) => fetch.mock.calls.filter(([p]) => p.endsWith(suffix))
  }
  const toDiff = async () => {
    await screen.findByRole('option', { name: /Cập nhật 901/ })
    fireEvent.change(screen.getByLabelText('Nạp vào'), { target: { value: 'mock_doc' } })
    fireEvent.click(button('Dán nội dung'))
    expect(button('Xem trước chunk').disabled).toBe(true)
    fireEvent.change(screen.getByLabelText('Nội dung văn bản'), { target: { value: 'Điều 1. [MOCK]' } })
    fireEvent.submit(button('Xem trước chunk').closest('form')!)
    expect(await screen.findByText('[MOCK] cảnh báo')).toBeTruthy()
  }

  it('đi đủ bốn bước, mặc định giữ bản sửa tay', async () => {
    const calls = start()
    await toDiff()
    expect(formOf(calls('/preview')[0]).get('metadata')).toContain('"doc_id":"mock_doc"')
    expect(calls('/preview')[0][1]?.headers).not.toHaveProperty('Content-Type')
    expect(document.body.textContent).not.toMatch(/null|undefined/) // trang rỗng hiện gạch ngang
    fireEvent.click(button(/Điều 2\]/))
    expect(within(screen.getByRole('dialog')).getByText('[MOCK] mới')).toBeTruthy()
    fireEvent.click(button('Đóng'))
    fireEvent.click(button('Xem khác biệt'))
    for (const name of ['Đổi nội dung 1', 'Thêm mới 1', 'Bị bỏ 1', 'Đã sửa tay 2', 'Giữ nguyên 1']) expect(button(name)).toBeTruthy()
    const manual = within(screen.getByRole('group', { name: 'Chunk đã sửa tay' }))
    expect(manual.getByText(/bị tắt tìm kiếm/)).toBeTruthy()
    expect(manual.getByRole<HTMLInputElement>('checkbox').checked).toBe(false)
    fireEvent.click(button('Nạp văn bản'))
    expect(calls('/ingestion/jobs')).toHaveLength(0)
    fireEvent.click(button('Tạo job nạp'))
    await waitFor(() => expect(window.location.hash).toBe(`#/ingestion/${JOB_ID}`))
    const form = formOf(calls('/ingestion/jobs')[0])
    expect([form.get('digest'), form.get('overwrite_manual_overrides')]).toEqual([HASH, null])
    expect(form.get('metadata')).toBe(formOf(calls('/preview')[0]).get('metadata'))
  })
  it('ghi đè bản sửa tay phải tick và gửi đúng số lượng', async () => {
    const calls = start()
    await toDiff()
    fireEvent.click(button('Xem khác biệt'))
    fireEvent.click(screen.getByRole('checkbox', { name: /Ghi đè cả 2 chunk/ }))
    fireEvent.click(button('Nạp văn bản'))
    expect(within(screen.getByRole('dialog')).getByText(/bị ghi đè hoặc xóa/)).toBeTruthy()
    fireEvent.click(button('Tạo job nạp'))
    await waitFor(() => expect(calls('/ingestion/jobs')).toHaveLength(1))
    const form = formOf(calls('/ingestion/jobs')[0])
    expect([form.get('overwrite_manual_overrides'), form.get('confirmed_manual_count')]).toEqual(['true', '2'])
  })
  it('dữ liệu đã đổi (409) thì khóa nút nạp và cho xem trước lại', async () => {
    const calls = start(() => ({ status: 409, body: { detail: { code: 'stale_preview', message: '[MOCK] đã đổi' } } }))
    await toDiff()
    fireEvent.click(button('Xem khác biệt'))
    fireEvent.click(button('Nạp văn bản'))
    fireEvent.click(button('Tạo job nạp'))
    fireEvent.click(await screen.findByRole('button', { name: 'Xem trước lại' }))
    await waitFor(() => expect(calls('/preview')).toHaveLength(2))
    expect(await screen.findByRole('button', { name: 'Xem khác biệt' })).toBeTruthy()
  })
})

describe('Theo dõi job', () => {
  it('hỏi lại tới khi xong, báo một lần, nêu văn bản đang tắt', async () => {
    const replies = [jobOf(), jobOf({ status: 'running', progress_current: 2 }),
      jobOf({ status: 'succeeded', progress_current: 4, result: { total_chunks: 4, embedded: 3, is_active: false } })]
    const fetch = mockFetch(() => ({ body: replies[Math.min(fetch.mock.calls.length, replies.length) - 1] }))
    const onDone = vi.fn()
    vi.useFakeTimers({ shouldAdvanceTime: true, advanceTimeDelta: 200 })
    try {
      render(<JobView id={JOB_ID} onDone={onDone} onLeave={vi.fn()} />)
      expect(await screen.findByText('0 / 4 chunks')).toBeTruthy()
      expect(await screen.findByText('2 / 4 chunks', {}, { timeout: 4000 })).toBeTruthy()
      expect(await screen.findByText(/đang tắt nên chưa được dùng/, {}, { timeout: 4000 })).toBeTruthy()
      await vi.advanceTimersByTimeAsync(5000)
    } finally {
      vi.useRealTimers()
    }
    expect(fetch.mock.calls).toHaveLength(3)
    expect(onDone).toHaveBeenCalledOnce()
    expect(screen.queryByRole('button', { name: 'Hủy job' })).toBeNull()
  })
  it('hủy phải xác nhận; job lỗi nêu dữ liệu không đổi', async () => {
    let job = jobOf({ status: 'running', progress_current: 1 })
    const fetch = mockFetch((path) => {
      if (path.endsWith('/cancel')) job = jobOf({ status: 'cancelled', progress_current: 1 })
      return { body: job }
    })
    render(<JobView id={JOB_ID} onDone={vi.fn()} onLeave={vi.fn()} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Hủy job' }))
    expect(fetch.mock.calls.every(([p]) => !p.endsWith('/cancel'))).toBe(true)
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Hủy job' }))
    expect(await screen.findByText(/Không có chunk nào trong cơ sở dữ liệu bị thay đổi/)).toBeTruthy()
  })
  it('Viewer: thông báo chỉ đọc, khóa mọi ô nhập, vẫn mở được lịch sử', async () => {
    mockFetch((path) => ({ body: path.includes('/ingestion/jobs') ? { rows: [jobOf()], total: 1 } : [mockDoc()] }))
    const page = (role: Role, known = true) => <RoleContext value={role}><Ingestion roleKnown={known} onDone={vi.fn()} /></RoleContext>
    const { container, rerender } = render(page('viewer', false))
    const notice = /Tài khoản Viewer chỉ xem được lịch sử job/
    const usable = () => container.querySelectorAll('form :is(input, select, textarea, button):enabled').length
    expect(screen.queryByText(notice)).toBeNull() // chưa biết quyền: khóa nhưng chưa kết luận là Viewer
    expect(usable()).toBe(0)
    rerender(page('viewer'))
    expect(screen.getByText(notice)).toBeTruthy()
    expect(usable()).toBe(0)
    fireEvent.click(button('Lịch sử job'))
    expect(await screen.findByText('901/QĐ-MOCK')).toBeTruthy()
    fireEvent.click(button('Nạp mới'))
    rerender(page('editor'))
    expect(screen.queryByText(notice)).toBeNull()
    expect(usable()).toBeGreaterThan(8)
  })
  it('lịch sử mở được từng job; đường dẫn chỉ nhận mã job hợp lệ', async () => {
    mockFetch((path) => (path.includes('/ingestion/jobs') ? { body: { rows: [jobOf({ status: 'failed' })], total: 1 } } : { body: [] }))
    render(<Ingestion onDone={vi.fn()} />)
    fireEvent.click(button('Lịch sử job'))
    fireEvent.click(await screen.findByRole('button', { name: /901\/QĐ-MOCK/ }))
    expect(parseRoute(window.location.hash)).toMatchObject({ page: 'ingestion', jobId: JOB_ID })
    expect(parseRoute('#/ingestion/../x').jobId).toBeUndefined()
  })
  it('rời job mở từ lịch sử thì về bước nạp mới, không về lịch sử', async () => {
    mockFetch((path) => ({ body: path.endsWith('/documents') ? [] : path.endsWith(JOB_ID) ? jobOf({ status: 'failed' }) : { rows: [], total: 0 } }))
    const { rerender } = render(<Ingestion onDone={vi.fn()} />)
    fireEvent.click(button('Lịch sử job'))
    rerender(<Ingestion jobId={JOB_ID} onDone={vi.fn()} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Về bước nạp' }))
    rerender(<Ingestion onDone={vi.fn()} />)
    expect(button('Nạp mới').getAttribute('aria-pressed')).toBe('true')
    expect(button('Xem trước chunk')).toBeTruthy()
  })
})

const REFUSAL = '[MOCK] câu từ chối'
const GOOD = '[MOCK] {{REFUSAL_MESSAGE}} [Số QĐ - Điều]'
const promptsOf = (): Prompts => ({
  refusal_message: REFUSAL, refusal_placeholder: '{{REFUSAL_MESSAGE}}', citation_marker: '[Số QĐ - ', max_chars: 60,
  prompts: (['system_prompt', 'query_rewrite'] as const).map((prompt_key) => ({
    prompt_key, active_version: 2, matches_file: prompt_key === 'query_rewrite',
    rules: ['not_empty', 'length', 'placeholder', ...(prompt_key === 'system_prompt' ? ['refusal', 'citation'] : [])].map((code) => ({ code, label: `luật ${code}` })),
    versions: [
      { version: 2, content: GOOD, change_note: '[MOCK] sửa', is_active: true, created_by: 'mock', created_at: '2026-01-02T00:00:00Z' },
      { version: 1, content: `${GOOD} xưa`, change_note: '[MOCK] đầu', is_active: false, created_by: 'mock', created_at: '2026-01-01T00:00:00Z' },
    ],
  })),
})

describe('Prompt Ops', () => {
  const start = (role: Role = 'super_admin', reply: Reply = { body: { active_version: 3 } }) => {
    const fetch = mockFetch((_, init) => (init.method === 'POST' ? reply : { body: promptsOf() }))
    const onTry = vi.fn()
    function Host() {
      const [drafts, setDrafts] = useState<Drafts>({})
      return <RoleContext value={role}><PromptOps drafts={drafts} onDraft={(k, c) => setDrafts((d) => ({ ...d, [k]: c }))} onTry={onTry} /></RoleContext>
    }
    render(<Host />)
    return { posts: () => fetch.mock.calls.filter(([, init]) => init?.method === 'POST'), onTry }
  }
  const type = async (value: string) => fireEvent.change(await screen.findByLabelText('Bản nháp'), { target: { value } })
  const failing = () => screen.getAllByRole('listitem').map((l) => l.textContent).filter((t) => t?.startsWith('Chưa đạt'))

  it('luật khớp máy chủ: thay biến câu từ chối, đếm theo ký tự', () => {
    const [p] = promptsOf().prompts
    const broken = (content: string) => checkRules(p, content, promptsOf()).filter((r) => !r.ok).map((r) => r.code)
    expect(broken(GOOD)).toEqual([])
    expect(broken(' ')).toEqual(['not_empty', 'refusal', 'citation'])
    expect(broken(`${GOOD} {{LA}}`)).toEqual(['placeholder'])
    expect(broken(GOOD + '😀'.repeat(60 - [...GOOD].length))).toEqual([])
    expect(broken(GOOD + 'x'.repeat(61 - GOOD.length))).toEqual(['length'])
  })
  it('kiểm luật khi gõ; lưu cần ghi chú, xem khác biệt và xác nhận', async () => {
    const { posts } = start()
    await type('[MOCK] thiếu luật')
    expect(failing()).toEqual(['Chưa đạt: luật refusal', 'Chưa đạt: luật citation'])
    expect(button('Lưu và bật').disabled).toBe(true)
    await type(`${GOOD} mới`)
    expect(failing()).toEqual([])
    expect(document.querySelector('ins')?.textContent).toContain('mới')
    expect(button('Lưu và bật').disabled).toBe(true)
    fireEvent.change(screen.getByLabelText(/Ghi chú thay đổi/), { target: { value: '[MOCK] lý do' } })
    fireEvent.click(button('Lưu và bật'))
    const dialog = within(screen.getByRole('dialog'))
    const save = dialog.getByRole<HTMLButtonElement>('button', { name: 'Lưu và bật' })
    expect(save.disabled).toBe(true)
    fireEvent.click(dialog.getByRole('checkbox'))
    fireEvent.click(save)
    expect(await screen.findByText(/Đã bật v3/)).toBeTruthy()
    expect(JSON.parse(String(posts()[0][1]?.body))).toEqual({ content: `${GOOD} mới`, change_note: '[MOCK] lý do', expected_active_version: 2 })
  })
  it('so sánh bản cũ và quay lại có xác nhận', async () => {
    const { posts } = start()
    fireEvent.click(await screen.findByRole('button', { name: 'So sánh v1' }))
    expect(document.querySelector('del')?.textContent).toContain('xưa')
    fireEvent.click(button('Quay lại v1'))
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('checkbox'))
    fireEvent.click(button('Quay lại bản này'))
    await screen.findByText(/Đã bật v3/)
    expect(posts()[0][0]).toBe('/api/admin/prompts/system_prompt/rollback/1')
    expect(JSON.parse(String(posts()[0][1]?.body))).toEqual({ expected_active_version: 2 })
  })
  it('người khác vừa đổi (409): giữ bản nháp và báo lỗi', async () => {
    start('super_admin', { status: 409, body: { detail: { code: 'version_conflict', message: '[MOCK] đã đổi' } } })
    await type(`${GOOD} mới`)
    fireEvent.change(screen.getByLabelText(/Ghi chú thay đổi/), { target: { value: 'x' } })
    fireEvent.click(button('Lưu và bật'))
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('checkbox'))
    fireEvent.click(within(screen.getByRole('dialog')).getByRole('button', { name: 'Lưu và bật' }))
    expect(await screen.findByText('[MOCK] đã đổi')).toBeTruthy()
    expect(screen.getByLabelText<HTMLTextAreaElement>('Bản nháp').value).toBe(`${GOOD} mới`)
  })
  it('Editor soạn và thử được, không lưu được', async () => {
    const { onTry } = start('editor')
    await type(`${GOOD} mới`)
    fireEvent.click(button('Thử trong Playground'))
    expect(onTry).toHaveBeenCalledOnce()
    expect(button('Lưu và bật').title).toBe('Cần quyền Super Admin')
    expect(button('Quay lại v1').disabled).toBe(true)
  })
})

describe('Playground sinh câu trả lời', () => {
  const result = {
    status: 'answered', answer: '[MOCK] đáp [901/QĐ-MOCK - Điều 1]', warnings: ['[MOCK] cảnh báo'], provider: 'fake:a', top_score: 0.6, threshold: 0.5,
    retrieved_ids: [], citations: [], timings_ms: { retrieve: 10, llm: 900 }, prompt_version: 2,
    sources: [{ chunk_id: 'mock_doc#1', citation: '[901/QĐ-MOCK - Điều 1]', doc_title: '[MOCK] tên', page: null, ocr_noisy_table: true, excerpt: null }],
  }
  const TAB = /Thử sinh câu trả lời/
  const start = (role: Role, reply: Reply = { body: result }, draft?: string) => {
    const fetch = mockFetch((path) => (path.endsWith('/playground/chat') ? reply : { body: [] }))
    render(<RoleContext value={role}><Playground seed="" draft={draft} /></RoleContext>)
    return () => fetch.mock.calls.filter(([p]) => p.endsWith('/playground/chat')).map(([, init]) => JSON.parse(String(init?.body)))
  }
  it('mặc định chỉ truy xuất; Viewer không mở được chế độ này', () => {
    start('viewer')
    expect(button('Chỉ truy xuất').getAttribute('aria-pressed')).toBe('true')
    expect([button(TAB).disabled, button(TAB).title]).toEqual([true, 'Cần quyền Editor'])
  })
  it('Editor thử với prompt đang bật rồi với bản nháp; trang rỗng không hiện null', async () => {
    const calls = start('editor', undefined, '[MOCK] nháp')
    fireEvent.change(screen.getByLabelText('Câu hỏi'), { target: { value: '[MOCK] hỏi' } })
    fireEvent.click(button(TAB))
    expect(calls()).toEqual([])
    fireEvent.click(button('Prompt đang bật'))
    fireEvent.submit(screen.getByLabelText('Câu hỏi').closest('form')!)
    expect(await screen.findByText('Prompt v2')).toBeTruthy()
    expect(screen.getByLabelText('Nguồn trích dẫn').textContent).not.toMatch(/null|Trang/)
    fireEvent.click(button('Bản nháp'))
    fireEvent.submit(screen.getByLabelText('Câu hỏi').closest('form')!)
    await waitFor(() => expect(calls()).toEqual([{ query: '[MOCK] hỏi' }, { query: '[MOCK] hỏi', prompt_override: '[MOCK] nháp' }]))
  })
  it('máy chủ bận (503) hiện thông báo của API', async () => {
    start('editor', { status: 503, body: { detail: '[MOCK] hệ thống bận' }, headers: { 'Retry-After': '5' } })
    fireEvent.change(screen.getByLabelText('Câu hỏi'), { target: { value: '[MOCK]' } })
    fireEvent.click(button(TAB))
    fireEvent.submit(screen.getByLabelText('Câu hỏi').closest('form')!)
    expect((await screen.findByRole('alert')).textContent).toBe('[MOCK] hệ thống bận')
  })
})

describe('Phân quyền theo vai trò', () => {
  const as = (role: Role, node: ReactNode) => render(<RoleContext value={role}>{node}</RoleContext>)

  it.each(ROLES)('%s: nút ghi khóa đúng theo quyền của API', async (role) => {
    const editor = allows(role, 'editor')
    const chunk = {
      ...chunkOf(1), doc_id: 'mock_doc', so_hieu: null, part_label: null, n_chars: 1, document_active: true, updated_at: '2026-01-01T00:00:00Z', updated_by: null,
      doc_title: null, ngay_ban_hanh: null, effective_date: null, ap_dung: null, chuong: null, muc: null, ocr_corrected: false, ocr_fixes: 0, search_choice: true, max_tokens: 480,
    }
    mockFetch((path) => {
      if (path.includes('/logs/')) return { body: mockTrace() }
      if (path.endsWith('/stats')) return { body: { total_sessions: 0, total_messages: 0, older_than_30_days: 0, older_than_90_days: 0, near_limit: 0, near_limit_from: 180, message_limit: 200, oldest_active_at: null } }
      if (path.endsWith('/cleanup')) return { body: { dry_run: true, older_than_days: 90, sessions: 2, messages: 4 } }
      return { body: path.includes('/audit-logs') ? { rows: [], total: 0 } : [mockDoc()] }
    })
    const docs = as(role, <Documents syncedAt={null} highlight={null} onSynced={vi.fn()} />)
    expect((await screen.findByRole<HTMLButtonElement>('switch')).disabled).toBe(!editor)
    expect(button(/Reindex/).disabled).toBe(!editor)
    docs.unmount()

    const trace = as(role, <TraceDrawer id={7} onClose={vi.fn()} onPlayground={vi.fn()} />)
    expect((await screen.findByRole<HTMLButtonElement>('button', { name: 'Xuất mẫu Golden Set' })).disabled).toBe(!editor)
    trace.unmount()

    const chunks = as(role, <ChunkEditor initial={chunk} onClose={vi.fn()} onSaved={vi.fn()} />)
    expect(screen.queryByRole('button', { name: 'Sửa nội dung' }) !== null).toBe(editor)
    expect(screen.getByRole<HTMLFieldSetElement>('group', { name: '' }).disabled).toBe(!editor)
    expect(document.body.textContent).not.toMatch(/null/)
    chunks.unmount()

    as(role, <Ops me="mock" />)
    expect(screen.queryByRole('button', { name: 'Tài khoản & Phân quyền' }) !== null).toBe(role === 'super_admin')
    fireEvent.click(button('Dọn phiên chat'))
    fireEvent.click(button('Chạy thử'))
    expect((await screen.findByRole<HTMLButtonElement>('button', { name: 'Xóa 2 phiên' })).disabled).toBe(role !== 'super_admin')
  })
  it.each([...ROLES.map((r) => [r, true] as const), ['viewer', false] as const])('chân sidebar hiện vai trò %s (gọi được /me: %s)', async (role, ok) => {
    sessionStorage.setItem('epu-rag-ops-token', 'mock')
    window.location.hash = '/documents'
    mockFetch((path) => {
      if (path === '/health') return { body: { status: 'ok', db: true, bm25_chunks: 3 } }
      if (path === '/api/admin/me') return ok ? { body: { username: 'mock_user', role } } : { status: 500 }
      if (path.startsWith('/api/admin/overview')) return { body: mockOverview('2026-01-01T00:00:00Z') }
      return { body: [mockDoc()] }
    })
    render(<App />)
    if (ok) expect((await screen.findByTitle('mock_user')).parentElement?.textContent).toBe(`mock_user${{ viewer: 'Viewer', editor: 'Editor', super_admin: 'Super Admin' }[role]}`)
    else expect(await screen.findByText(/thao tác ghi đang bị khóa/)).toBeTruthy()
    expect((await screen.findByRole<HTMLButtonElement>('switch')).disabled).toBe(!ok || role === 'viewer')
  })
})

describe('Tài khoản và Runtime', () => {
  const user = (username: string, role: Role): User => ({ username, role, is_active: true, created_at: '2026-01-01T00:00:00Z', last_login_at: null })
  const start = (write: Reply, onSelfChange?: () => void) => {
    const fetch = mockFetch((path, init) => {
      if (path.includes('/users')) return init.method === 'GET' ? { body: [user('mock_a', 'super_admin'), user('mock_b', 'viewer')] } : write
      if (path.endsWith('/system/health')) return { body: {
        rate_limit_backend: 'memory_fallback', bm25_index_version: 5, bm25_loaded_version: 4, bm25_chunk_count: 3, embed_timeout_s: 30, max_concurrent_chats: 8,
        active_chats: 1, prompt_versions: { system_prompt: 2 }, active_ingestion_job: jobOf({ status: 'running', progress_current: 1 }) } }
      return { body: { rows: [], total: 0 } }
    })
    render(<Ops me="mock_a" onSelfChange={onSelfChange} />)
    return () => fetch.mock.calls.filter(([, i]) => i?.method !== 'GET').map(([p, i]) => [i?.method, p, JSON.parse(String(i?.body))])
  }
  it('khóa và đổi vai trò phải xác nhận; không tự khóa được; lỗi giữ hộp thoại', async () => {
    const writes = start({ status: 409, body: { detail: { code: 'last_super_admin', message: '[MOCK] người cuối' } } })
    fireEvent.click(button('Tài khoản & Phân quyền'))
    expect((await screen.findByRole<HTMLButtonElement>('button', { name: 'Khóa mock_a' })).disabled).toBe(true)
    fireEvent.click(button('Khóa mock_b'))
    expect(writes()).toEqual([])
    fireEvent.click(button('Khóa tài khoản'))
    await waitFor(() => expect(writes()).toEqual([['PATCH', '/api/admin/users/mock_b', { is_active: false }]]))
    fireEvent.click(await screen.findByRole('button', { name: 'Hủy' }))
    fireEvent.change(screen.getByLabelText('Vai trò của mock_a'), { target: { value: 'editor' } })
    fireEvent.click(button('Đổi vai trò'))
    expect(await screen.findByText('[MOCK] người cuối')).toBeTruthy()
    expect(writes()[1][2]).toEqual({ role: 'editor' })
    expect(screen.getByLabelText<HTMLSelectElement>('Vai trò của mock_a').value).toBe('super_admin')
  })
  it('tự đổi vai trò của mình thì báo để tải lại quyền; đổi người khác thì không', async () => {
    const onSelfChange = vi.fn()
    start({ body: user('mock_a', 'editor') }, onSelfChange)
    fireEvent.click(button('Tài khoản & Phân quyền'))
    for (const [name, calls] of [['mock_b', 0], ['mock_a', 1]] as const) {
      fireEvent.change(await screen.findByLabelText(`Vai trò của ${name}`), { target: { value: 'editor' } })
      fireEvent.click(button('Đổi vai trò'))
      expect(await screen.findByText(`Đã cập nhật ${name}.`)).toBeTruthy()
      expect(onSelfChange).toHaveBeenCalledTimes(calls)
    }
  })
  it('tạo tài khoản xong xóa mật khẩu khỏi biểu mẫu', async () => {
    const writes = start({ status: 201, body: user('mock_c', 'viewer') })
    fireEvent.click(button('Tài khoản & Phân quyền'))
    fireEvent.change(screen.getByLabelText('Tên đăng nhập'), { target: { value: 'mock_c' } })
    fireEvent.change(screen.getByLabelText(/Mật khẩu/), { target: { value: 'mock-mat-khau' } })
    fireEvent.submit(button('Tạo tài khoản').closest('form')!)
    expect(await screen.findByText('Đã tạo tài khoản mock_c.')).toBeTruthy()
    expect(writes()[0]).toEqual(['POST', '/api/admin/users', { username: 'mock_c', password: 'mock-mat-khau', role: 'viewer' }])
    expect(screen.getByLabelText<HTMLInputElement>(/Mật khẩu/).value).toBe('')
  })
  it('Runtime nêu Redis lỗi, BM25 chưa đồng bộ và job đang chạy', async () => {
    start({})
    fireEvent.click(button('Runtime'))
    expect(await screen.findByText(/Không kết nối được Redis/)).toBeTruthy()
    expect(screen.getByText('v4 / v5')).toBeTruthy()
    expect(screen.getByRole('link', { name: /mock_doc: Đang chạy 1\/4/ }).getAttribute('href')).toBe(`#/ingestion/${JOB_ID}`)
  })
})
