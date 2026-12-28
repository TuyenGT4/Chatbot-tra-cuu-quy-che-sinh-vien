import { vi } from 'vitest'
import type { AdminDocument, Overview, Trace } from '../api/types'

export interface Reply { status?: number; body?: unknown; headers?: Record<string, string> }

/** fetch giả: trả lời theo hàm `handler`, ghi lại các lần gọi. */
export function mockFetch(handler: (path: string, init: RequestInit) => Reply) {
  const fn = vi.fn(async (path: string, init: RequestInit = {}) => {
    const { status = 200, body = {}, headers } = handler(path, init)
    return new Response(JSON.stringify(body), { status, headers })
  })
  vi.stubGlobal('fetch', fn)
  return fn
}

export const mockDoc = (over: Partial<AdminDocument> = {}): AdminDocument => ({
  doc_id: 'mock_doc', so_hieu: '901/QĐ-MOCK', doc_title: '[MOCK] Văn bản', ap_dung: null, effective_date: '2026-01-02',
  is_active: true, total_chunks: 9, active_chunks: 6, noisy_table_chunks: 1, eligible_chunks: 6, ...over,
})

export const mockTrace = (over: Partial<Trace> = {}): Trace => ({
  id: 7, session_id: 's', created_at: '2026-01-01T18:30:00Z', status: 'answered', provider: 'fake:a', is_fallback: false,
  question: { content: '[MOCK] còn cái đó thì sao', standalone_question: '[MOCK] câu độc lập', rewrite_reason: 'ok' },
  history: [],
  retrieval: {
    recorded: true, threshold: 0.5, top_score: 0.62,
    chunks: [{
      rank: 1, chunk_id: 'mock_doc#1', doc_id: 'mock_doc', citation: '[901/QĐ-MOCK - Điều 1]', dense_score: 0.62, dense_rank: 1,
      dense_backfilled: false, bm25_score: 3.2, bm25_rank: 2, rrf_score: 0.0325, ocr_noisy_table: false, cited: true, text: '[MOCK] toàn văn',
    }],
  },
  sources: [], answer: '**[MOCK]** đáp [901/QĐ-MOCK - Điều 1]. <script>x</script>', warnings: [],
  timings_ms: { rewrite: 100, retrieve: 50, ttft: 200, llm: 500, total: 550, wall: 700 }, ...over,
})

const none = { count: 0, pct: 0 }
const noTime = { n: 0, p50: null, p95: null }
export const mockOverview = (syncedAt: string): Overview => ({
  window: { days: '7', from: '2026-01-01T05:00:00Z', to: '2026-01-08T05:00:00Z' },
  totals: { turns: 3, sessions: 1, unanswered_questions: 0 },
  status: [{ status: 'error', count: 2, pct: 66.7 }, { status: 'unverified', ...none }],
  warnings: { ocr_noisy_table: none, unverified: none },
  providers: { primary: 'fake:a', fallback_count: 0, fallback_pct: 0, by_provider: [] },
  score_histogram: {
    threshold: 0.5, no_score: 0,
    buckets: [{ min: null, max: 0.5, count: 0 }, { min: 0.5, max: 0.55, count: 3 }, { min: 0.55, max: null, count: 0 }],
  },
  latency_ms: { rewrite: noTime, retrieve: noTime, ttft: noTime, wall: noTime },
  top_documents: [],
  system: {
    active_documents_count: 1, total_documents_count: 1, active_chunks_count: 3, total_chunks_count: 3,
    bm25_chunk_count: 3, bm25_last_synced_at: syncedAt, bm25_in_sync: true,
  },
})
