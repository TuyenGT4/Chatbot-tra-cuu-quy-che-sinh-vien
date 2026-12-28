import type { HieuLuc, JobStatus, Role, Status } from '../api/types'

const TZ = 'Asia/Ho_Chi_Minh'
export const NONE = '–'

export const STATUS_LABELS: Record<Status, string> = {
  answered: 'Đã trả lời',
  refused_threshold: 'Từ chối L1',
  refused_llm: 'Từ chối L2',
  unverified: 'Chưa xác minh',
  error: 'Lỗi',
}
export const STATUSES = Object.keys(STATUS_LABELS) as Status[]

export const WARNING_LABELS: Record<string, string> = {
  ocr_noisy_table: 'Bảng OCR nhiễu',
  unverified: 'Chưa xác minh',
  other: 'Cảnh báo khác',
}

export const HIEU_LUC_LABELS: Record<HieuLuc, string> = { con_hieu_luc: 'Còn hiệu lực', bi_sua_doi: 'Bị sửa đổi' }
export const CONTENT_LABELS: Record<string, string> = {
  noi_dung: 'Nội dung', mau_bieu: 'Mẫu biểu', quyet_dinh: 'Quyết định', phu_luc: 'Phụ lục', mo_dau: 'Mở đầu',
}
export const ACTION_LABELS: Record<string, string> = {
  'chunk.update': 'Sửa chunk', 'chunk.force_override': 'Ghi đè bản sửa tay', 'document.set_active': 'Bật/tắt văn bản',
  'index.reindex': 'Đồng bộ BM25', 'sessions.cleanup': 'Dọn phiên chat', 'ingestion.create': 'Tạo job nạp', 'ingestion.cancel': 'Hủy job nạp',
  'document.ingest': 'Nạp văn bản', 'document.force_override': 'Nạp lại từ file', 'chunk.ingest_override': 'Nạp đè bản sửa tay',
  'chunk.ingest_search_off': 'Tắt chunk sửa tay đã bị bỏ', 'prompt.seed': 'Tạo prompt v1 từ file', 'prompt.activate': 'Lưu và bật prompt',
  'prompt.rollback': 'Quay lại prompt cũ', 'user.create': 'Tạo tài khoản', 'user.update': 'Sửa tài khoản',
}
export const ROLE_LABELS: Record<Role, string> = { viewer: 'Viewer', editor: 'Editor', super_admin: 'Super Admin' }
export const JOB_LABELS: Record<JobStatus, string> = {
  queued: 'Đang chờ', running: 'Đang chạy', succeeded: 'Thành công', failed: 'Lỗi', cancelled: 'Đã hủy',
}

const REWRITE_REASONS: Record<string, string> = {
  first_turn: 'Lượt đầu của phiên nên không viết lại.',
  llm_error: 'Gọi LLM viết lại bị lỗi, đã dùng câu gốc.',
  invalid_output: 'Kết quả viết lại không hợp lệ, đã dùng câu gốc.',
}
/** Lý do KHÔNG viết lại; lượt cũ không lưu lý do nên suy từ thời gian viết lại. */
export function rewriteNote(reason: string | null, rewriteMs: number | undefined): string {
  if (reason && REWRITE_REASONS[reason]) return REWRITE_REASONS[reason]
  return rewriteMs ? 'Có gọi viết lại nhưng không dùng được kết quả.' : 'Không viết lại câu hỏi.'
}

// Điểm và ngưỡng (0.50) dùng dấu chấm thập phân nên mọi số đều theo; hàng nghìn cách bằng khoảng trắng hẹp
export const fmtInt = (n: number | null | undefined): string =>
  n == null ? NONE : String(n).replace(/\B(?=(\d{3})+$)/g, '\u202f')
export const fmtPct = (n: number): string => `${Number(n.toFixed(1))}%`
export const fmtScore = (n: number | null | undefined, digits = 3): string => (n == null ? NONE : n.toFixed(digits))

/** Dưới 1 giây ghi ms, từ 1 giây ghi giây. */
export function fmtMs(ms: number | null | undefined): string {
  if (ms == null) return NONE
  return Math.round(ms) < 1000 ? `${Math.round(ms)} ms` : `${(ms / 1000).toFixed(ms < 9_950 ? 2 : 1)} s`
}

const dateTime = new Intl.DateTimeFormat('vi-VN', {
  timeZone: TZ, day: '2-digit', month: '2-digit', year: 'numeric', hour: '2-digit', minute: '2-digit', second: '2-digit',
  hourCycle: 'h23',
})
export function fmtDateTime(iso: string | null | undefined): string {
  if (!iso) return NONE
  const p = Object.fromEntries(dateTime.formatToParts(new Date(iso)).map((x) => [x.type, x.value]))
  return `${p.day}/${p.month}/${p.year} ${p.hour}:${p.minute}:${p.second}`
}
const isoDate = new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit' })
/** Ngày theo giờ Việt Nam, dạng `YYYY-MM-DD` cho ô chọn ngày và API. */
export const fmtIsoDate = (iso: string): string => isoDate.format(new Date(iso))

/** Chỉ ghi giờ nếu là hôm nay; khác ngày thì thêm ngày để khỏi hiểu nhầm. */
export function fmtSyncTime(iso: string | null | undefined, now = new Date()): string {
  if (!iso) return NONE
  const [day, time] = fmtDateTime(iso).split(' ')
  return fmtIsoDate(iso) === fmtIsoDate(now.toISOString()) ? time : `${time} ${day.slice(0, 5)}`
}

/** Ngày thuần `YYYY-MM-DD`: không qua Date để khỏi lệch múi giờ. */
export function fmtDate(iso: string | null | undefined): string {
  const m = iso?.match(/^(\d{4})-(\d{2})-(\d{2})/)
  return m ? `${m[3]}/${m[2]}/${m[1]}` : NONE
}

export type Stage = 'rewrite' | 'retrieve' | 'ttft' | 'generate' | 'rest'
export const STAGE_LABELS: Record<Stage, string> = {
  rewrite: 'Viết lại',
  retrieve: 'Truy xuất',
  ttft: 'Chờ chữ đầu',
  generate: 'Sinh câu trả lời',
  rest: 'Còn lại',
}

/** Các mốc trong timings_ms lồng nhau (ttft ⊂ llm ⊂ wall); đổi thành các chặng nối tiếp cộng lại bằng wall. */
export function latencyStages(t: Record<string, number>): { stage: Stage; ms: number }[] {
  const { rewrite = 0, retrieve = 0, llm = 0 } = t
  const ttft = Math.min(t.ttft ?? 0, llm)
  const generate = llm - ttft
  const rest = Math.max(0, (t.wall ?? 0) - rewrite - retrieve - llm)
  const all: Record<Stage, number> = { rewrite, retrieve, ttft, generate, rest }
  return (Object.keys(all) as Stage[]).map((stage) => ({ stage, ms: all[stage] })).filter((s) => s.ms > 0)
}

export function bucketLabel(min: number | null, max: number | null): string {
  if (min === null) return `<${max?.toFixed(2)}`
  if (max === null) return `≥${min.toFixed(2)}`
  return `${min.toFixed(2)}–${(max - 0.01).toFixed(2)}`
}
