/** Kiểu dữ liệu khớp src/rag/api/schemas_admin.py và schemas_ops.py. */

export type Status = 'answered' | 'refused_threshold' | 'refused_llm' | 'unverified' | 'error'
export type Days = '1' | '7' | '30' | 'all'
export type WarningFilter = 'ocr_noisy_table' | 'unverified' | 'any'
export type LatencyKey = 'rewrite' | 'retrieve' | 'ttft' | 'wall'

export interface CountPct { count: number; pct: number }
export interface ScoreBucket { min: number | null; max: number | null; count: number }
export interface Percentiles { n: number; p50: number | null; p95: number | null }

export interface Overview {
  window: { days: Days; from: string | null; to: string }
  totals: { turns: number; sessions: number; unanswered_questions: number }
  status: (CountPct & { status: Status })[]
  warnings: { ocr_noisy_table: CountPct; unverified: CountPct }
  providers: {
    primary: string | null
    fallback_count: number
    fallback_pct: number
    by_provider: { provider: string; count: number; is_fallback: boolean }[]
  }
  score_histogram: { threshold: number; no_score: number; buckets: ScoreBucket[] }
  latency_ms: Record<LatencyKey, Percentiles>
  top_documents: { doc_id: string; so_hieu: string | null; doc_title: string | null; turns: number }[]
  system: {
    active_documents_count: number
    total_documents_count: number
    active_chunks_count: number
    total_chunks_count: number
    bm25_chunk_count: number | null
    bm25_last_synced_at: string | null
    bm25_in_sync: boolean
  }
}

export interface LogRow {
  id: number
  created_at: string
  question: string | null
  status: Status | null
  top_score: number | null
  provider: string | null
  session_id: string | null
  rewritten: boolean
  is_fallback: boolean
  wall_ms: number | null
  warning_codes: string[]
}

export interface LogQuery {
  search: string
  statuses: Status[]
  provider: string
  warning: WarningFilter | ''
  minScore: string
  maxScore: string
  /** Cận trên không tính chính nó (`<` thay vì `<=`), dùng cho cột biểu đồ. */
  maxExclusive: boolean
  dateFrom: string
  dateTo: string
  /** Khoảng ngày suy từ cửa sổ thời gian của Tổng quan; chỉ để hiển thị ghi chú. */
  fromOverview: boolean
  offset: number
}

export interface ScoredChunk {
  rank: number
  chunk_id: string
  doc_id: string
  citation: string | null
  dense_score: number | null
  dense_rank: number | null
  dense_backfilled: boolean | null
  bm25_score: number | null
  bm25_rank: number | null
  rrf_score: number | null
  ocr_noisy_table: boolean
  text: string | null
}

export interface TraceChunk extends ScoredChunk { cited: boolean }

export interface Trace {
  id: number
  session_id: string
  created_at: string
  status: Status | null
  provider: string | null
  is_fallback: boolean
  question: { content: string | null; standalone_question: string | null; rewrite_reason: string | null }
  history: { question: string; answer: string; status: Status | null; created_at: string }[]
  retrieval: { recorded: boolean; threshold: number | null; top_score: number | null; chunks: TraceChunk[] }
  sources: Record<string, unknown>[]
  answer: string
  warnings: string[]
  timings_ms: Record<string, number>
}

export interface AdminDocument {
  doc_id: string
  so_hieu: string | null
  doc_title: string | null
  ap_dung: string | null
  effective_date: string | null
  is_active: boolean
  total_chunks: number
  active_chunks: number
  noisy_table_chunks: number
  eligible_chunks: number | null
}

export interface ReindexReport {
  file_chunks: number
  missing_in_db: number
  changed: number
  searchable: number
  bm25_last_synced_at?: string
  bm25_chunk_count?: number
}

export interface PlaygroundRequest {
  query: string
  top_k: number
  include_inactive: boolean
  doc_id: string | null
  threshold_preview: number
}

export interface PlaygroundChunk extends ScoredChunk {
  hieu_luc: string | null
  bi_sua_doi_boi: string | null
  ap_dung: string | null
  tim_kiem_mac_dinh: boolean
  document_active: boolean
}

export interface PlaygroundResult {
  retrieve_ms: number
  top_dense_score: number | null
  threshold_preview: number
  pass_threshold: boolean
  include_inactive: boolean
  chunks: PlaygroundChunk[]
}

export interface Health { status: string; db: boolean; bm25_chunks: number | null }
