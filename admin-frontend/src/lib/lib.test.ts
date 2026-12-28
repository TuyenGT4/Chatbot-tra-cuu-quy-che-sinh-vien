import { describe, expect, it } from 'vitest'
import { logParams } from '../api/client'
import type { ScoreBucket } from '../api/types'
import { isCitation, splitCitations } from './citations'
import { bucketQuery, justBelow, statusQuery } from './drilldown'
import { STATUSES, STATUS_LABELS, bucketLabel, fmtDate, fmtDateTime, fmtInt, fmtMs, fmtPct, fmtScore, fmtSyncTime, latencyStages, rewriteNote } from './format'
import { parseRoute } from './route'

describe('định dạng', () => {
  it('đủ nhãn cho năm trạng thái', () => {
    expect(STATUSES).toHaveLength(5)
    expect(STATUS_LABELS.refused_threshold).toBe('Từ chối L1')
  })
  it('điểm, phần trăm, giá trị trống', () => {
    expect(fmtScore(0.5)).toBe('0.500')
    expect(fmtScore(null)).toBe('–')
    expect(fmtPct(43.6)).toBe('43.6%')
    expect(fmtInt(1234567)).toBe('1\u202f234\u202f567')
  })
  it.each([[0, '0 ms'], [171.5, '172 ms'], [999.6, '1.00 s'], [1790, '1.79 s'], [34255, '34.3 s'], [null, '–']])('độ trễ %s', (ms, text) => {
    expect(fmtMs(ms)).toBe(text)
  })
  it('giờ hiển thị theo Việt Nam, ngày thuần không lệch', () => {
    expect(fmtDateTime('2026-01-01T18:30:00Z')).toBe('02/01/2026 01:30:00')
    expect(fmtDate('2026-01-02')).toBe('02/01/2026')
    expect(fmtDate(null)).toBe('–')
  })
  it('mốc đồng bộ BM25: giờ Việt Nam, khác ngày thì thêm ngày', () => {
    const synced = '2026-01-01T16:40:12Z'
    expect(fmtSyncTime(synced, new Date('2026-01-01T16:59:00Z'))).toBe('23:40:12')
    expect(fmtSyncTime(synced, new Date('2026-01-01T17:01:00Z'))).toBe('23:40:12 01/01')
    expect(fmtSyncTime(null)).toBe('–')
  })
  it('nhãn khoảng điểm', () => {
    expect([bucketLabel(null, 0.4), bucketLabel(0.5, 0.55), bucketLabel(0.65, null)]).toEqual(['<0.40', '0.50–0.54', '≥0.65'])
  })
  it('lý do không viết lại, kể cả lượt cũ', () => {
    expect(rewriteNote('first_turn', 0)).toMatch(/Lượt đầu/)
    expect(rewriteNote(null, 900)).toMatch(/không dùng được/)
    expect(rewriteNote(null, 0)).toBe('Không viết lại câu hỏi.')
  })
})

describe('chặng độ trễ', () => {
  it('tách các mốc lồng nhau, tổng bằng wall', () => {
    const stages = latencyStages({ rewrite: 100, retrieve: 50, ttft: 200, llm: 500, total: 550, wall: 700 })
    expect(stages.map((s) => [s.stage, s.ms])).toEqual([['rewrite', 100], ['retrieve', 50], ['ttft', 200], ['generate', 300], ['rest', 50]])
    expect(stages.reduce((n, s) => n + s.ms, 0)).toBe(700)
  })
  it('lượt bị chặn ở Lớp 1 không có chặng LLM', () => {
    expect(latencyStages({ rewrite: 0, retrieve: 20, total: 20, wall: 20 })).toEqual([{ stage: 'retrieve', ms: 20 }])
    expect(latencyStages({})).toEqual([])
  })
})

describe('trích dẫn', () => {
  it('chỉ nhận dạng ngoặc có số hiệu hoặc Điều/Khoản', () => {
    const parts = splitCitations('[MOCK] ý [901/QĐ-MOCK - Điều 1], [902/QĐ-MOCK - Khoản 2].')
    expect(parts.filter(isCitation)).toEqual(['[901/QĐ-MOCK - Điều 1]', '[902/QĐ-MOCK - Khoản 2]'])
    expect(parts.join('')).toBe('[MOCK] ý [901/QĐ-MOCK - Điều 1], [902/QĐ-MOCK - Khoản 2].')
  })
})

describe('định tuyến', () => {
  it.each([
    ['', 'overview', null], ['#/documents/a-b', 'documents', null], ['#/la', 'overview', null], ['#/traces', 'traces', null], ['#/traces/12', 'traces', 12],
    ['#/traces/0', 'traces', null], ['#/traces/x', 'traces', null], 
  ])('%s', (hash, page, traceId) => expect(parseRoute(hash)).toEqual({ page, traceId, docId: null }))
  it('mở đúng văn bản từ Tổng quan', () => {
    expect(parseRoute('#/documents/mock_doc')).toEqual({ page: 'documents', traceId: null, docId: 'mock_doc' })
  })
})

describe('drill-down từ Tổng quan', () => {
  // 18:30Z ngày 01/01 là 01:30 ngày 02/01 ở Việt Nam
  const window = { days: '7' as const, from: '2026-01-01T18:30:00Z', to: '2026-01-08T18:30:00Z' }
  const all = { days: 'all' as const, from: null, to: window.to }
  const params = (q: Parameters<typeof logParams>[0]) => Object.fromEntries(logParams(q))

  it('theo trạng thái, giữ khoảng ngày Việt Nam', () => {
    expect(params(statusQuery(window, 'error'))).toEqual({ limit: '50', offset: '0', status: 'error', date_from: '2026-01-02', date_to: '2026-01-09' })
    expect(params(statusQuery(all, 'answered'))).toEqual({ limit: '50', offset: '0', status: 'answered' })
  })
  it('theo cột điểm: cận dưới tính cả, cận trên không', () => {
    const p = params(bucketQuery(all, { min: 0.5, max: 0.55, count: 1 }))
    expect(p.min_score).toBe('0.50')
    expect(Math.fround(Number(p.max_score))).toBeLessThan(Math.fround(0.55))
    expect(params(bucketQuery(all, { min: null, max: 0.4, count: 1 }))).not.toHaveProperty('min_score')
    expect(params(bucketQuery(all, { min: 0.65, max: null, count: 1 }))).not.toHaveProperty('max_score')
  })
  it('các cột phủ kín, mỗi điểm REAL thuộc đúng một cột', () => {
    const edges = [null, 0.4, 0.5, 0.55, 0.65, null]
    const buckets: ScoreBucket[] = edges.slice(1).map((max, i) => ({ min: edges[i], max, count: 1 }))
    for (const edge of [0.4, 0.5, 0.55, 0.65]) {
      for (const score of [justBelow(edge), Math.fround(edge)]) { // giá trị như cột REAL lưu
        const hits = buckets.filter((b) => {
          const { min_score, max_score } = params(bucketQuery(all, b))
          return (!min_score || score >= Math.fround(Number(min_score))) && (!max_score || score <= Math.fround(Number(max_score)))
        })
        expect(hits).toHaveLength(1)
      }
    }
  })
})
