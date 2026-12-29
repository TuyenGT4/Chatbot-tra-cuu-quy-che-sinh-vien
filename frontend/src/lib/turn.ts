import type { AnswerStatus, ChatEvent, HistoryMessage, Source } from '../api/types'

/** Trạng thái một lượt trả lời, cùng quy tắc với src/rag/ui/turn.py. */
export interface Turn {
  text: string
  finished: boolean
  status: AnswerStatus | 'stopped' | null
  sources: Source[]
  warnings: string[]
  error: string | null
  standaloneQuestion: string | null
}

export interface Notice {
  kind: 'info' | 'warning'
  lines: string[]
}

export const EMPTY_TURN: Turn = {
  text: '', finished: false, status: null, sources: [], warnings: [], error: null, standaloneQuestion: null,
}

const DEFAULT_ERROR = 'Đã có lỗi xảy ra, vui lòng thử lại.'
const UNVERIFIED = 'Câu trả lời chưa xác minh được trích dẫn. Hãy đối chiếu văn bản gốc trước khi sử dụng.'
const OCR_NOISY = 'Nguồn trích dẫn có bảng bị nhiễu khi số hóa (OCR), hãy đối chiếu bản PDF gốc.'
const STOPPED_EMPTY = 'Phản hồi đã được dừng trước khi hoàn tất.' // không có phần chữ nào để hiện
const INFO: Partial<Record<NonNullable<Turn['status']>, string>> = {
  refused_threshold: 'Không có đoạn văn bản nào đủ liên quan nên hệ thống không gọi mô hình ngôn ngữ.',
  refused_llm: 'Các đoạn văn bản truy xuất được không đủ thông tin để trả lời câu hỏi này.',
  stopped: 'Bạn đã dừng câu trả lời này, nội dung có thể chưa đầy đủ và chưa được kiểm tra trích dẫn.',
}

export function applyEvent(turn: Turn, ev: ChatEvent): Turn {
  switch (ev.event) {
    case 'meta':
      return { ...turn, standaloneQuestion: ev.data.rewritten ? ev.data.standalone_question : null }
    case 'delta':
      return { ...turn, text: turn.text + ev.data.text }
    case 'sources': // câu trả lời cuối thay phần đã stream (có thể đã đổi sau hậu kiểm)
      return {
        ...turn, text: ev.data.answer, status: ev.data.status,
        sources: ev.data.sources, warnings: ev.data.warnings,
      }
    case 'done':
      return { ...turn, finished: true, status: ev.data.status }
    case 'error':
      return failedTurn(ev.data.message)
    default:
      return turn // sự kiện mới API thêm sau này: bỏ qua
  }
}

export function failedTurn(message: string): Turn {
  return { ...EMPTY_TURN, finished: true, status: 'error', error: message || DEFAULT_ERROR }
}

export function turnFromHistory(m: HistoryMessage): Turn {
  if (m.status === 'error') return failedTurn(m.content)
  if (m.status === 'stopped') return { ...EMPTY_TURN, finished: true, status: 'stopped' }
  return {
    ...EMPTY_TURN, text: m.content, finished: true, status: m.status,
    sources: m.sources ?? [], warnings: m.warnings ?? [],
  }
}

/** Các hộp thông báo dưới câu trả lời: cảnh báo (vàng) gộp một hộp, thông tin (xanh) một hộp. */
export function turnNotices(turn: Turn): Notice[] {
  const warnings = [...(turn.status === 'unverified' ? [UNVERIFIED] : []), ...turn.warnings]
  // API đã kèm cảnh báo OCR có số trang; chỉ thêm câu chung khi vì lý do nào đó không có
  if (turn.sources.some((s) => s.ocr_noisy_table) && !turn.warnings.some((w) => w.includes('OCR'))) {
    warnings.push(OCR_NOISY)
  }
  const stoppedEmpty = turn.status === 'stopped' && !turn.text
  const info = stoppedEmpty ? STOPPED_EMPTY : turn.status ? INFO[turn.status] : undefined
  return [
    ...(warnings.length ? [{ kind: 'warning' as const, lines: warnings }] : []),
    ...(info ? [{ kind: 'info' as const, lines: [info] }] : []),
  ]
}

const WAIT_SHOW_AFTER_S = 2

/** Phần số giây gắn sau dòng "Đang tra cứu…"; rỗng trong 2 giây đầu để câu trả lời nhanh không bị nhấp nháy số. */
export function waitSuffix(elapsedMs: number): string {
  const seconds = Math.floor(elapsedMs / 1000)
  return seconds < WAIT_SHOW_AFTER_S ? '' : ` (${seconds}s)`
}
