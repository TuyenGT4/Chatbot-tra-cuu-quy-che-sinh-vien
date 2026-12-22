import { expect, test } from 'vitest'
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
  const turn = applyEvent(streamed, { event: 'sources', data: final({ status: 'refused_llm' }) })
  expect(turn.text).toBe('[MOCK] cuối')
  expect(turnNotices(turn)[0].kind).toBe('info')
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

test('thứ tự ưu tiên apiBase và chặn giao thức lạ', () => {
  expect(readConfig('?api=https://a.test/', 'http://b.test').apiBase).toBe('https://a.test')
  expect(readConfig('?api=javascript:alert(1)', 'http://b.test/').apiBase).toBe('http://b.test')
  expect(readConfig('').apiBase).toBe('http://127.0.0.1:8000')
})

test('trang file:// (origin "null") không có hostOrigin', () => {
  expect(readConfig('?embed=1&host=null')).toMatchObject({ embedded: true, hostOrigin: null })
  expect(readConfig('?embed=1&host=http://p.test').hostOrigin).toBe('http://p.test')
})

test('số giây chờ chỉ hiện từ giây thứ 2', () => {
  expect([0, 1999, 2000, 12_700].map(waitSuffix)).toEqual(['', '', ' (2s)', ' (12s)'])
})
