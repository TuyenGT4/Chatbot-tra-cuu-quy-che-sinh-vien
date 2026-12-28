import { fireEvent, render, screen, waitFor, within } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'
import { App } from './App'
import { getToken } from './api/client'
import { ScoreBar } from './components/ui'
import { Documents, impactText } from './features/documents/Documents'
import { Histogram } from './features/overview/Histogram'
import { Playground } from './features/playground/Playground'
import { TraceDrawer, TraceView } from './features/traces/TraceDrawer'
import { Traces } from './features/traces/Traces'
import { EMPTY_QUERY } from './lib/drilldown'
import { mockDoc, mockFetch, mockOverview, mockTrace } from './test/mock'

const { chunks: [traceChunk] } = mockTrace().retrieval
const playgroundReply = (score: number) => ({
  body: {
    retrieve_ms: 12, top_dense_score: score, threshold_preview: 0.5, pass_threshold: score >= 0.5, include_inactive: false,
    chunks: [{ ...traceChunk, dense_score: score, hieu_luc: 'bi_sua_doi', bi_sua_doi_boi: '902/QĐ-MOCK', ap_dung: null, tim_kiem_mac_dinh: false, document_active: true }],
  },
})

describe('App', () => {
  it('đăng nhập sai hiện lỗi; API trả 401 thì về trang đăng nhập', async () => {
    let ok = false
    mockFetch((path) => {
      if (path === '/health') return { body: { status: 'ok', db: true, bm25_chunks: 3 } }
      if (path !== '/api/admin/login') return { status: 401 }
      return ok ? { body: { access_token: 'mock' } } : { status: 401, body: { detail: '[MOCK] sai mật khẩu' } }
    })
    render(<App />)
    const submit = () => fireEvent.submit(screen.getByRole('button', { name: 'Đăng nhập' }).closest('form')!)
    submit()
    expect((await screen.findByRole('alert')).textContent).toBe('[MOCK] sai mật khẩu')
    ok = true
    submit()
    expect(await screen.findByText(/Phiên đăng nhập đã hết hạn/)).toBeTruthy()
    expect(getToken()).toBeNull()
  })
})

describe('Từ Tổng quan', () => {
  const start = async () => {
    sessionStorage.setItem('epu-rag-ops-token', 'mock')
    let synced = '2026-01-01T16:40:12Z'
    const fetch = mockFetch((path, init) => {
      if (path === '/health') return { body: { status: 'ok', db: true, bm25_chunks: 3 } }
      if (path.startsWith('/api/admin/overview')) return { body: mockOverview(synced) }
      if (path === '/api/admin/me') return { body: { username: 'mock', role: 'super_admin' } }
      if (path.startsWith('/api/admin/logs')) return { body: [], headers: { 'X-Total-Count': '0' } }
      if (init.method === 'POST') {
        synced = '2026-01-02T16:41:13Z'
        return { body: { file_chunks: 3, missing_in_db: 0, changed: 0, searchable: 3, bm25_last_synced_at: synced } }
      }
      return { body: [mockDoc()] }
    })
    render(<App />)
    const lastLogs = () => new URL(fetch.mock.calls.filter(([p]) => p.startsWith('/api/admin/logs')).at(-1)![0], 'http://x').searchParams
    return { lastLogs }
  }

  it('bấm trạng thái mở nhật ký đã lọc; trạng thái 0 lượt không bấm được', async () => {
    const { lastLogs } = await start()
    fireEvent.click(await screen.findByRole('button', { name: /^Lỗi: xem 2 lượt/ }))
    expect(screen.queryByRole('button', { name: /^Chưa xác minh/ })).toBeNull()
    await screen.findByText(/lọc trọn ngày/)
    expect(window.location.hash).toBe('#/traces')
    expect([lastLogs().getAll('status'), lastLogs().get('date_from'), lastLogs().get('date_to')]).toEqual([['error'], '2026-01-01', '2026-01-08'])
  })
  it('mở cột điểm bằng phím Enter, thanh lọc ghi rõ cận trên', async () => {
    const { lastLogs } = await start()
    fireEvent.keyDown(await screen.findByRole('link', { name: /điểm 0.50–0.54/ }), { key: 'Enter' })
    expect((await screen.findByText(/^Điểm từ/)).textContent).toBe('Điểm từ 0.50 đến dưới 0.55.')
    expect(lastLogs().get('min_score')).toBe('0.50')
    expect(Number(lastLogs().get('max_score'))).toBeLessThan(0.55)
    fireEvent.change(screen.getByLabelText('Điểm đến'), { target: { value: '0.6' } })
    await waitFor(() => expect(lastLogs().get('max_score')).toBe('0.6'))
    expect(screen.queryByText(/^Điểm từ/)).toBeNull()
  })
  it('mốc đồng bộ BM25 cập nhật ngay sau Reindex', async () => {
    await start()
    expect(await screen.findByTitle('01/01/2026 23:40:12')).toBeTruthy()
    fireEvent.click(screen.getByRole('link', { name: 'Kho văn bản' }))
    window.location.hash = '/documents'
    fireEvent.click(await screen.findByRole('button', { name: /Reindex/ }))
    const confirm = screen.getByRole('button', { name: 'Đồng bộ lại' })
    expect(confirm.className).not.toContain('danger')
    fireEvent.click(confirm)
    expect(await screen.findAllByTitle('02/01/2026 23:41:13')).toHaveLength(2)
  })
})

describe('ScoreBar và Histogram', () => {
  it('nêu đạt hay dưới ngưỡng', () => {
    render(<><ScoreBar score={0.5} threshold={0.5} /><ScoreBar score={0.49} threshold={0.5} /><ScoreBar score={null} threshold={0.5} /></>)
    expect(screen.getAllByRole('img').map((e) => e.getAttribute('aria-label'))).toEqual([
      'Điểm dense 0.500, đạt ngưỡng 0.50', 'Điểm dense 0.490, dưới ngưỡng 0.50'])
    expect(screen.getByText('không lưu điểm')).toBeTruthy()
  })
  it('chỉ vẽ vạch khi ngưỡng trùng mép khoảng', () => {
    const buckets = [{ min: null, max: 0.5, count: 2 }, { min: 0.5, max: null, count: 5 }]
    const { rerender } = render(<Histogram buckets={buckets} threshold={0.5} noScore={1} onSelect={vi.fn()} />)
    expect(screen.getByText('Ngưỡng L1 0.50')).toBeTruthy()
    rerender(<Histogram buckets={buckets} threshold={0.47} noScore={0} onSelect={vi.fn()} />)
    expect(screen.queryByText(/Ngưỡng L1/)).toBeNull()
  })
})

describe('Trace', () => {
  it('hiện đủ năm khối, chip trích dẫn, không chạy HTML thô', () => {
    const { container } = render(<TraceView trace={mockTrace()} />)
    expect(screen.getAllByRole('heading', { level: 3 }).map((h) => h.textContent?.[0])).toEqual(['1', '2', '3', '4', '5'])
    expect(screen.getByText('[MOCK] câu độc lập')).toBeTruthy()
    expect(container.querySelector('.cite')?.textContent).toBe('901/QĐ-MOCK - Điều 1')
    expect(container.querySelector('script')).toBeNull()
  })
  it('lượt cũ báo không lưu điểm; cảnh báo unverified và OCR', () => {
    const base = mockTrace()
    render(<TraceView trace={mockTrace({
      status: 'unverified', sources: [{ ocr_noisy_table: true }],
      retrieval: { ...base.retrieval, recorded: false, threshold: null, chunks: [{ ...traceChunk, dense_score: null, rrf_score: null }] },
    })} />)
    expect(screen.getByText(/không lưu Top-K/)).toBeTruthy()
    expect(screen.getByText('không lưu điểm')).toBeTruthy()
    expect(screen.getByText(/Không trích dẫn nào khớp/)).toBeTruthy()
    expect(screen.getByText(/nhiễu OCR/)).toBeTruthy()
  })
  it('đóng bằng Esc và mở câu đã viết lại trong Playground', async () => {
    mockFetch(() => ({ body: mockTrace() }))
    const onClose = vi.fn()
    const onPlayground = vi.fn()
    render(<TraceDrawer id={7} onClose={onClose} onPlayground={onPlayground} />)
    fireEvent.click(await screen.findByRole('button', { name: 'Mở trong Playground' }))
    expect(onPlayground).toHaveBeenCalledWith('[MOCK] câu độc lập')
    fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
    expect(onClose).toHaveBeenCalledOnce()
  })
  it('bảng nhật ký: phân trang theo tổng và lọc nhanh vùng nhạy cảm', async () => {
    mockFetch((path) => path.startsWith('/api/admin/logs')
      ? { headers: { 'X-Total-Count': '120' }, body: [{ id: 7, created_at: '2026-01-01T00:00:00Z', question: '[MOCK] hỏi', status: 'answered', top_score: 0.5, provider: 'fake:a', session_id: 's', rewritten: true, is_fallback: true, wall_ms: 900, warning_codes: ['unverified'] }] }
      : { body: { providers: { by_provider: [] } } })
    const onQuery = vi.fn()
    render(<Traces query={EMPTY_QUERY} onQuery={onQuery} traceId={null} providers={[]} onPlayground={vi.fn()} />)
    const row = (await screen.findByText('[MOCK] hỏi')).closest('tr')!
    expect(within(row).getByText('Rewritten')).toBeTruthy()
    expect(within(row).getByText('Dự phòng')).toBeTruthy()
    expect(screen.getByText('1–1 / 120 lượt')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Trang sau' }))
    expect(onQuery).toHaveBeenLastCalledWith({ ...EMPTY_QUERY, offset: 50 })
    fireEvent.click(screen.getByRole('button', { name: /Vùng nhạy cảm/ }))
    expect(onQuery).toHaveBeenLastCalledWith({ ...EMPTY_QUERY, minScore: '0.45', maxScore: '0.55' })
    fireEvent.click(row)
    expect(window.location.hash).toBe('#/traces/7')
  })
})

describe('Kho văn bản', () => {
  it('nêu đúng số chunk bị ảnh hưởng', () => {
    expect(impactText({ kind: 'toggle', doc: mockDoc() })).toContain('loại 6 chunk')
    expect(impactText({ kind: 'toggle', doc: mockDoc({ is_active: false, active_chunks: 0 }) })).toContain('6 / 9 chunk')
    expect(impactText({ kind: 'toggle', doc: mockDoc({ is_active: false, eligible_chunks: 0 }) })).toContain('không thêm chunk nào')
  })
  it.each([[true, 'Tắt văn bản', 'danger'], [false, 'Bật văn bản', 'primary']])('đang bật = %s: nút %s kiểu %s', async (active, label, tone) => {
    mockFetch(() => ({ body: [mockDoc({ is_active: active })] }))
    render(<Documents syncedAt={null} highlight={null} onSynced={vi.fn()} />)
    fireEvent.click(await screen.findByRole('switch'))
    expect(screen.getByRole('button', { name: label }).className.split(' ')).toContain(tone)
  })
  it('chỉ gọi PATCH sau khi xác nhận; lỗi giữ modal', async () => {
    let fail = true
    const fetch = mockFetch((_, init) => {
      if (init.method !== 'PATCH') return { body: [mockDoc()] }
      return fail ? { status: 500, body: { detail: '[MOCK] lỗi file' } } : { body: { file_chunks: 9, missing_in_db: 0, changed: 6, searchable: 3 } }
    })
    const patches = () => fetch.mock.calls.filter(([, init]) => init?.method === 'PATCH')
    const onSynced = vi.fn()
    render(<Documents syncedAt={null} highlight="mock_doc" onSynced={onSynced} />)
    fireEvent.click(await screen.findByRole('switch'))
    expect(screen.getByRole('row', { current: true }).textContent).toContain('901/QĐ-MOCK')
    expect(patches()).toHaveLength(0)
    fireEvent.click(screen.getByRole('button', { name: 'Tắt văn bản' }))
    expect(await screen.findByText('[MOCK] lỗi file')).toBeTruthy()
    fail = false
    fireEvent.click(screen.getByRole('button', { name: 'Tắt văn bản' }))
    expect(await screen.findByText(/Đã tắt 901\/QĐ-MOCK: đổi 6 chunk/)).toBeTruthy()
    expect(patches()[1][0]).toBe('/api/admin/documents/mock_doc')
    expect(patches()[1][1]?.body).toBe('{"is_active":false}')
    expect(onSynced).toHaveBeenCalledOnce()
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})

describe('Playground', () => {
  it('tự chạy câu được mở sẵn; kéo ngưỡng đổi kết luận mà không gọi lại API', async () => {
    const fetch = mockFetch((path) => path.endsWith('/retrieve') ? playgroundReply(0.52) : { body: [mockDoc()] })
    render(<Playground seed="[MOCK] hỏi" />)
    expect(await screen.findByText('ĐẠT')).toBeTruthy()
    expect(screen.getByText('Đã bị sửa đổi bởi 902/QĐ-MOCK')).toBeTruthy()
    expect(screen.getByText('Đang ẩn khỏi tìm kiếm')).toBeTruthy()
    const calls = fetch.mock.calls.length
    fireEvent.change(screen.getByRole('slider'), { target: { value: '0.6' } })
    expect(screen.getByText('BỊ CHẶN')).toBeTruthy()
    expect(fetch.mock.calls).toHaveLength(calls)
  })
  it('gửi đủ tham số khi gồm chunk ẩn', async () => {
    const fetch = mockFetch((path) => path.endsWith('/retrieve') ? playgroundReply(0.3) : { body: [mockDoc()] })
    render(<Playground seed="" />)
    fireEvent.change(screen.getByLabelText('Câu hỏi'), { target: { value: '[MOCK] hỏi' } })
    fireEvent.click(screen.getByRole('checkbox'))
    expect(screen.getByText(/lệch nhẹ so với chat thật/)).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: '20' }))
    await screen.findByRole('option', { name: /901/ })
    fireEvent.change(screen.getByLabelText('Văn bản'), { target: { value: 'mock_doc' } })
    fireEvent.submit(screen.getByLabelText('Câu hỏi').closest('form')!)
    await waitFor(() => expect(screen.getByText('BỊ CHẶN')).toBeTruthy())
    const call = fetch.mock.calls.find(([path]) => path.endsWith('/retrieve'))!
    expect(JSON.parse(String(call[1]?.body))).toEqual({ query: '[MOCK] hỏi', top_k: 20, include_inactive: true, doc_id: 'mock_doc', threshold_preview: 0.5 })
  })
})
