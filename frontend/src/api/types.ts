/** Kiểu dữ liệu khớp src/rag/api/schemas.py, chat.py và generation/pipeline.py (sources_as_dicts). */

export type AnswerStatus = 'answered' | 'refused_threshold' | 'refused_llm' | 'unverified' | 'error'

export interface Source {
  chunk_id: string
  citation: string
  doc_title: string
  so_hieu: string
  page: string
  ap_dung: string
  ocr_noisy_table: boolean
  excerpt: string
}

export interface MetaData {
  session_id: string
  standalone_question: string
  rewritten: boolean
  rewrite_reason: string
  top_score: number | null
  threshold: number
  passed_threshold: boolean
  retrieved: { chunk_id: string; citation: string }[]
}

export interface SourcesData {
  status: AnswerStatus
  answer: string
  sources: Source[]
  citations: { raw: string; valid: boolean; exact: boolean; chunk_ids: string[] }[]
  warnings: string[]
}

export interface DoneData {
  session_id: string
  message_id: number
  status: AnswerStatus
  provider: string | null
  timings_ms: Record<string, number>
}

export type ChatEvent =
  | { event: 'meta'; data: MetaData }
  | { event: 'delta'; data: { text: string } }
  | { event: 'sources'; data: SourcesData }
  | { event: 'done'; data: DoneData }
  | { event: 'error'; data: { code: string; message: string } }

export interface HistoryMessage {
  id: number
  role: 'user' | 'assistant'
  content: string
  status: AnswerStatus | 'stopped' | null // stopped: lượt bị dừng trước khi hoàn tất
  sources: Source[] | null
  warnings: string[] | null
  created_at: string
}

export interface SessionDetail {
  session_id: string
  created_at: string
  messages: HistoryMessage[]
}
