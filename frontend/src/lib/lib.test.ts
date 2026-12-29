import { expect, test, vi } from 'vitest'
import type { Source, SourcesData } from '../api/types'
import { readConfig } from './config'
import { applyEvent, EMPTY_TURN, turnFromHistory, turnNotices, waitSuffix } from './turn'

const source = (noisy: boolean): Source => ({
  chunk_id: 'c1', citation: '[MOCK - Điều 1]', doc_title: '[MOCK]', so_hieu: 'MOCK', page: '1', ap_dung: '',
  ocr_noisy_table: noisy, excerpt: '[MOCK]',
})
const final = (over: Partial<SourcesData>): SourcesData => ({
  status: 'answered', answer: '[MOCK] cuối', sources: [], citations: [], warnings: [], ...over,
})

test('answer của sự kiện sources thay phần đã stream', () => {
  const streamed = applyEvent(EMPTY_TURN, { event: 'delta', data: { text: 'nháp' } })
  const turn = applyEvent(streamed, { event: 'sources', data: final({}) })
  expect(turn.text).toBe('[MOCK] cuối')
})

test('từ chối: chỉ hiện câu từ chối, không kèm hộp giải thích kỹ thuật', () => {
  const live = applyEvent(EMPTY_TURN, { event: 'sources', data: final({ status: 'refused', answer: '[MOCK] từ chối' }) })
  const restored = turnFromHistory({
    id: 1, role: 'assistant', content: '[MOCK] từ chối', status: 'refused', sources: [], warnings: [], created_at: '',
  })
  for (const turn of [live, restored]) {
    expect(turn).toMatchObject({ text: '[MOCK] từ chối', error: null, sources: [] })
    expect(turnNotices(turn)).toEqual([])
  }
})

test('unverified và ocr_noisy_table bật cảnh báo, câu trả lời thường thì không', () => {
  const notices = (over: Partial<SourcesData>) =>
    turnNotices(applyEvent(EMPTY_TURN, { event: 'sources', data: final(over) }))
  expect(notices({})).toEqual([])
  expect(notices({ status: 'unverified' })[0].kind).toBe('warning')
  expect(notices({ sources: [source(true)] })[0].lines).toHaveLength(1)
  expect(notices({ sources: [source(true)], warnings: ['bảng nhiễu OCR tr. 1'] })[0].lines).toHaveLength(1)
})

test('lịch sử: lượt lỗi hiện dạng lỗi, trường null thành mảng rỗng', () => {
  const base = { id: 1, role: 'assistant' as const, sources: null, warnings: null, created_at: '' }
  expect(turnFromHistory({ ...base, content: '[MOCK] lỗi', status: 'error' }).error).toBe('[MOCK] lỗi')
  expect(turnFromHistory({ ...base, content: 'a', status: 'answered' })).toMatchObject({ text: 'a', sources: [], finished: true })
})

test('lượt bị dừng: thông tin trung tính, không phải hộp lỗi; còn phần chữ thì nói rõ chưa đầy đủ', () => {
  const turn = turnFromHistory({
    id: 1, role: 'assistant', content: '[MOCK]', status: 'stopped', sources: null, warnings: null, created_at: '',
  })
  expect(turn.error).toBeNull()
  expect(turnNotices(turn)).toEqual([{ kind: 'info', lines: ['Phản hồi đã được dừng trước khi hoàn tất.'] }])
  expect(turnNotices({ ...turn, text: '[MOCK] dở' })[0].lines[0]).toContain('chưa đầy đủ')
})

test('?api= chỉ được nhận khi origin nằm trong danh sách cho phép', () => {
  const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
  const env = { apiBase: 'https://b.test', allowedOrigins: 'https://a.test, https://c.test:8443/' }
  const apiBase = (api: string) => readConfig(`?api=${encodeURIComponent(api)}`, env).apiBase
  expect(apiBase('https://a.test/v1/')).toBe('https://a.test/v1')
  expect(apiBase('https://c.test:8443')).toBe('https://c.test:8443')
  expect(apiBase('https://b.test/api')).toBe('https://b.test/api') // cùng origin với API mặc định
  expect(warn).not.toHaveBeenCalled()

  const bad = ['https://evil.test', 'http://a.test', 'https://c.test', 'https://a.test.evil.test',
    'https://a.test@evil.test', 'javascript:alert(1)', 'null']
  for (const api of bad) expect(apiBase(api)).toBe('https://b.test')
  expect(warn).toHaveBeenCalledTimes(bad.length)
  warn.mockRestore()
})

test('localhost và 127.0.0.1 thay nhau được khi dev, cùng cổng', () => {
  const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})
  const local = '?api=http://localhost:8000'
  expect(readConfig(local, { dev: true }).apiBase).toBe('http://localhost:8000')
  expect(readConfig(local).apiBase).toBe('http://127.0.0.1:8000')
  expect(readConfig('?api=http://localhost:9999', { dev: true }).apiBase).toBe('http://127.0.0.1:8000')
  warn.mockRestore()
})

test('không có ?api= thì dùng VITE_API_BASE_URL, rồi tới mặc định', () => {
  expect(readConfig('', { apiBase: 'http://b.test/' }).apiBase).toBe('http://b.test')
  expect(readConfig('').apiBase).toBe('http://127.0.0.1:8000')
})

test('trang file:// (origin "null") không có hostOrigin', () => {
  expect(readConfig('?embed=1&host=null')).toMatchObject({ embedded: true, hostOrigin: null })
  expect(readConfig('?embed=1&host=http://p.test').hostOrigin).toBe('http://p.test')
})

test('số giây chờ chỉ hiện từ giây thứ 2', () => {
  expect([0, 1999, 2000, 12_700].map(waitSuffix)).toEqual(['', '', ' (2s)', ' (12s)'])
})
