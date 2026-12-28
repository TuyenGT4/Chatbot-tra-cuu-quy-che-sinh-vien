/** Kiểu dữ liệu khớp src/rag/api/schemas_admin.py, schemas_ops.py và schemas_governance.py. */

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
  prompt_versions?: Record<string, number> | null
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
  /** `console`: văn bản nạp qua trang quản trị, rag.ingest bỏ qua. */
  managed_by?: 'file' | 'console'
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

export type HieuLuc = 'con_hieu_luc' | 'bi_sua_doi'
export type ChunkGroup = 'all' | 'searchable' | 'noisy' | 'amended' | 'manual'
export interface ChunkQuery { search: string; group: ChunkGroup; contentType: string; offset: number }

export interface ChunkRow {
  chunk_id: string
  doc_id: string
  so_hieu: string | null
  article: string | null
  article_title: string | null
  khoan: string | null
  part_label: string | null
  page: string | null
  citation: string
  loai_noi_dung: string | null
  n_chars: number | null
  n_tokens: number | null
  hieu_luc: HieuLuc | null
  tim_kiem_mac_dinh: boolean
  ocr_noisy_table: boolean
  manual_override: boolean
  document_active: boolean
  updated_at: string
  updated_by: string | null
}
export interface ChunkList { rows: ChunkRow[]; total: number; counts: Record<ChunkGroup, number> }

export interface ChunkDetail extends ChunkRow {
  doc_title: string | null
  bi_sua_doi_boi: string | null
  ngay_ban_hanh: string | null
  effective_date: string | null
  ap_dung: string | null
  chuong: string | null
  muc: string | null
  ocr_corrected: boolean
  ocr_fixes: number
  /** Dòng đầu là tiêu đề do chunk.py dựng, không sửa được. */
  text: string
  /** Cờ tìm kiếm khi văn bản đang bật; null = API không xác định được. */
  search_choice: boolean | null
  max_tokens: number
}

/** Chỉ gồm các trường cần đổi. */
export interface ChunkPatch {
  updated_at: string
  text?: string
  tim_kiem_mac_dinh?: boolean
  ocr_noisy_table?: boolean
  hieu_luc?: HieuLuc
  ap_dung?: string | null
  bi_sua_doi_boi?: string | null
  verified_against_source?: boolean
  allow_over_limit?: boolean
}
export interface ChunkPatchResult {
  chunk: ChunkDetail
  changed: boolean
  reembedded: boolean
  bm25_last_synced_at: string | null
  bm25_chunk_count: number | null
}

export type GoldenCategory = 'dieu_khoan_le' | 'bang_cong_thuc' | 'tinh_huong' | 'xung_dot_331_543' | 'ngoai_pham_vi'
export interface GoldenRequest { message_id: number; expected_chunk_ids: string[]; category: GoldenCategory; notes: string | null }
export type GoldenItem = Record<string, unknown> & { id: string }
export interface GoldenResult { items: GoldenItem[]; warnings: string[] }

export type Snapshot = Record<string, unknown> | null
export interface AuditRow {
  id: number
  created_at: string
  admin_username: string
  action: string
  target_type: string
  target_id: string | null
  ip_address: string | null
  before_json: Snapshot
  after_json: Snapshot
}
export interface AuditList { rows: AuditRow[]; total: number }
export interface AuditQuery { action: string; admin: string; dateFrom: string; dateTo: string; offset: number }

export interface EvalReports {
  available: boolean
  warning: string | null
  reports: { id: string; title: string; file: string; updated_at: string; markdown: string }[]
}

export interface SessionStats {
  total_sessions: number
  total_messages: number
  older_than_30_days: number
  older_than_90_days: number
  near_limit: number
  near_limit_from: number
  message_limit: number
  oldest_active_at: string | null
}
export interface CleanupResult { dry_run: boolean; older_than_days: number; sessions: number; messages: number }

/** Kiểu dữ liệu khớp src/rag/api/schemas_console.py. */
export type Role = 'viewer' | 'editor' | 'super_admin'
export interface Me { username: string; role: Role }
export interface User { username: string; role: Role; is_active: boolean; created_at: string; last_login_at: string | null }

export type StartPart = 'auto' | 'decision' | 'body'
export interface IngestionMeta {
  doc_id: string
  so_hieu: string
  doc_title: string
  chu_de?: string
  doi_tuong?: string
  ap_dung?: string
  effective_date?: string
  ngay_ban_hanh?: string
  hieu_luc: HieuLuc
  bi_sua_doi_boi?: string
  start_part: StartPart
}
/** Đầu vào của bước xem trước; tạo job phải gửi lại đúng như vậy. */
export interface IngestionSource { meta: IngestionMeta; file: File }

export type ChunkChange = 'added' | 'changed' | 'unchanged' | 'kept_manual'
export interface PreviewChunk {
  chunk_id: string
  change: ChunkChange
  citation: string
  article: string | null
  article_title: string | null
  khoan: string | null
  loai_noi_dung: string
  hieu_luc: HieuLuc
  bi_sua_doi_boi: string | null
  tim_kiem_mac_dinh: boolean
  ocr_noisy_table: boolean
  page: string | null
  n_tokens: number
  text: string
  old_text: string | null
  manual_override: boolean
}
export interface RemovedChunk { chunk_id: string; citation: string; text: string; manual_override: boolean }
export interface DiffCounts {
  added: number
  changed: number
  unchanged: number
  kept_manual: number
  removed: number
  manual_removed: number
  /** Tổng số chunk đã sửa tay bị ảnh hưởng: kept_manual + manual_removed. */
  manual_override: number
}
export interface Preview {
  digest: string
  doc_id: string
  document_exists: boolean
  document_active: boolean | null
  start_part: 'decision' | 'body'
  stats: { total: number; searchable: number; over_limit: number; max_tokens: number; tokens: { min: number; p50: number; p95: number; max: number } }
  diff: DiffCounts
  warnings: string[]
  unplaced_lines: string[]
  unplaced_count: number
  chunks: PreviewChunk[]
  removed: RemovedChunk[]
}

export type JobStatus = 'queued' | 'running' | 'succeeded' | 'failed' | 'cancelled'
export interface Job {
  job_id: string
  doc_id: string
  status: JobStatus
  progress_current: number
  progress_total: number
  cancel_requested: boolean
  summary: Record<string, unknown>
  result: Record<string, unknown> | null
  error_message: string | null
  created_by: string
  created_at: string
  started_at: string | null
  finished_at: string | null
}
export interface JobList { rows: Job[]; total: number }

export type PromptKey = 'system_prompt' | 'query_rewrite'
export interface PromptVersion {
  version: number
  content: string
  change_note: string
  is_active: boolean
  created_by: string
  created_at: string
}
export interface PromptInfo {
  prompt_key: PromptKey
  active_version: number | null
  matches_file: boolean
  rules: { code: string; label: string }[]
  versions: PromptVersion[]
}
export interface Prompts {
  prompts: PromptInfo[]
  refusal_message: string
  refusal_placeholder: string
  citation_marker: string
  max_chars: number
}

export interface SystemHealth {
  rate_limit_backend: 'memory' | 'redis' | 'memory_fallback'
  bm25_index_version: number | null
  bm25_loaded_version: number | null
  bm25_chunk_count: number | null
  embed_timeout_s: number
  max_concurrent_chats: number
  active_chats: number
  prompt_versions: Partial<Record<PromptKey, number>>
  active_ingestion_job: Job | null
}

export interface DryRunSource { chunk_id: string; citation: string; doc_title: string | null; page: string | null; ocr_noisy_table: boolean; excerpt: string | null }
export interface DryRunResult {
  status: Status
  answer: string
  sources: DryRunSource[]
  warnings: string[]
  provider: string | null
  top_score: number | null
  threshold: number
  retrieved_ids: string[]
  timings_ms: Record<string, number>
  /** null = dùng bản nháp gửi kèm. */
  prompt_version: number | null
}
