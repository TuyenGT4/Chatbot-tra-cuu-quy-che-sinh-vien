import type { ChunkDetail, ChunkPatch, HieuLuc } from '../../api/types'

/** Bản nháp của trình sửa chunk; tách khỏi giao diện để kiểm thử được. */
export interface Draft {
  body: string
  /** Cờ tìm kiếm khi văn bản đang bật; null = chưa xác định, phải chọn trước khi lưu. */
  searchable: boolean | null
  noisy: boolean
  hieuLuc: HieuLuc
  apDung: string
  amendedBy: string
}

export function splitText(text: string): { header: string; body: string } {
  const at = text.indexOf('\n')
  return at < 0 ? { header: text, body: '' } : { header: text.slice(0, at), body: text.slice(at + 1) }
}

export const toDraft = (c: ChunkDetail): Draft => ({
  body: splitText(c.text).body, searchable: c.search_choice, noisy: c.ocr_noisy_table, hieuLuc: c.hieu_luc ?? 'con_hieu_luc',
  apDung: c.ap_dung ?? '', amendedBy: c.bi_sua_doi_boi ?? '',
})

/** Điều khoản bị sửa đổi và mẫu biểu không bao giờ được tìm kiếm (RULES.md mục 2). */
export const searchLocked = (c: ChunkDetail, d: Draft): boolean => d.hieuLuc === 'bi_sua_doi' || c.loai_noi_dung === 'mau_bieu'

export const setHieuLuc = (d: Draft, hieuLuc: HieuLuc): Draft =>
  hieuLuc === 'bi_sua_doi' ? { ...d, hieuLuc, searchable: false } : { ...d, hieuLuc, amendedBy: '' }

export function changedFields(c: ChunkDetail, d: Draft): (keyof Draft)[] {
  const base = toDraft(c)
  return (Object.keys(base) as (keyof Draft)[]).filter((k) => d[k] !== base[k])
}

/** Chỉ gửi trường đã đổi, để không đè lên giá trị người khác vừa sửa. */
export function buildPatch(c: ChunkDetail, d: Draft): ChunkPatch {
  const changed = new Set(changedFields(c, d))
  return {
    updated_at: c.updated_at,
    ...(changed.has('body') && { text: `${splitText(c.text).header}\n${d.body}` }),
    ...(changed.has('searchable') && d.searchable !== null && { tim_kiem_mac_dinh: d.searchable }),
    ...(changed.has('noisy') && { ocr_noisy_table: d.noisy }),
    ...(changed.has('hieuLuc') && { hieu_luc: d.hieuLuc }),
    ...(changed.has('apDung') && { ap_dung: d.apDung.trim() || null }),
    ...(changed.has('amendedBy') && { bi_sua_doi_boi: d.amendedBy.trim() || null }),
  }
}

export function draftProblem(d: Draft): string | null {
  if (!d.body.trim()) return 'Nội dung chunk không được để trống.'
  if (d.hieuLuc === 'bi_sua_doi' && !d.amendedBy.trim()) return 'Cần ghi số hiệu văn bản sửa đổi.'
  if (d.searchable === null) return 'Cần chọn có cho tìm kiếm chunk này hay không.'
  return null
}

/** Chunk vừa bị sửa ở nơi khác: giữ các trường mình đã sửa, các trường còn lại lấy theo bản mới. */
export function rebase(old: ChunkDetail, fresh: ChunkDetail, d: Draft): Draft {
  return { ...toDraft(fresh), ...Object.fromEntries(changedFields(old, d).map((k) => [k, d[k]])) }
}

/** Ước tính theo tỉ lệ token trên ký tự của chính chunk; số chính xác do máy chủ đếm khi lưu. */
export function estimateTokens(c: ChunkDetail, body: string): number | null {
  const { header } = splitText(c.text)
  return c.n_tokens ? Math.round(((header.length + 1 + body.length) * c.n_tokens) / c.text.length) : null
}
