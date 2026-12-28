import type { AdminDocument, HieuLuc, IngestionMeta, IngestionSource, StartPart } from '../../api/types'

/** Biểu mẫu bước 1; tách khỏi giao diện để kiểm thử được. Máy chủ kiểm tra lại toàn bộ. */
export interface MetaForm {
  /** Mã văn bản đang có, hoặc '' nếu nạp văn bản mới. */
  existing: string
  doc_id: string
  so_hieu: string
  doc_title: string
  ap_dung: string
  chu_de: string
  doi_tuong: string
  ngay_ban_hanh: string
  effective_date: string
  hieu_luc: HieuLuc
  bi_sua_doi_boi: string
  start_part: StartPart
  input: 'file' | 'text'
  file: File | null
  text: string
}

export const EMPTY_FORM: MetaForm = {
  existing: '', doc_id: '', so_hieu: '', doc_title: '', ap_dung: '', chu_de: '', doi_tuong: '', ngay_ban_hanh: '', effective_date: '',
  hieu_luc: 'con_hieu_luc', bi_sua_doi_boi: '', start_part: 'auto', input: 'file', file: null, text: '',
}
export const ACCEPT = '.pdf,.txt,.md'
const MB = 1024 * 1024
const MAX_PDF_BYTES = 15 * MB
const MAX_TEXT_BYTES = 2 * MB

/** Chọn văn bản đang có thì điền sẵn thông tin của nó; nguồn đã chọn được giữ. */
export function pickDocument(form: MetaForm, doc: AdminDocument | undefined): MetaForm {
  const { input, file, text, start_part } = form
  return {
    ...EMPTY_FORM, input, file, text, start_part,
    ...(doc && {
      existing: doc.doc_id, doc_id: doc.doc_id, so_hieu: doc.so_hieu ?? '', doc_title: doc.doc_title ?? '', ap_dung: doc.ap_dung ?? '',
      effective_date: doc.effective_date?.slice(0, 10) ?? '',
    }),
  }
}

export const sourceFile = (f: MetaForm): File | null =>
  f.input === 'file' ? f.file : f.text.trim() ? new File([f.text], 'van-ban-dan.txt', { type: 'text/plain' }) : null

export function formProblem(f: MetaForm, documentIds: string[]): string | null {
  if (!/^[a-z0-9]+(_[a-z0-9]+)*$/.test(f.doc_id) || f.doc_id.length < 3) return 'Mã văn bản chỉ gồm chữ thường không dấu, số và dấu gạch dưới, từ 3 ký tự.'
  if (!f.existing && documentIds.includes(f.doc_id)) return 'Mã văn bản này đã có. Hãy chọn văn bản đó ở ô đầu tiên nếu muốn cập nhật.'
  if (!/\d+\s*\/\s*\S+/.test(f.so_hieu)) return 'Số hiệu phải có dạng số/loại-cơ quan để trích dẫn kiểm tra được.'
  if (f.doc_title.trim().length < 3) return 'Cần nhập tên văn bản.'
  if ([f.so_hieu, f.doc_title, f.ap_dung, f.chu_de, f.doi_tuong].some((v) => /[[\]|]/.test(v))) return 'Các ô thông tin không được chứa dấu ngoặc vuông hoặc dấu |.'
  if (f.hieu_luc === 'bi_sua_doi' && !f.bi_sua_doi_boi.trim()) return 'Cần ghi số hiệu văn bản sửa đổi.'
  const file = sourceFile(f)
  if (!file) return f.input === 'file' ? 'Cần chọn file PDF, TXT hoặc MD.' : 'Cần dán nội dung văn bản.'
  const pdf = /\.pdf$/i.test(file.name)
  if (file.size > (pdf ? MAX_PDF_BYTES : MAX_TEXT_BYTES)) return pdf ? 'File PDF vượt quá 15 MB.' : 'Văn bản vượt quá 2 MB.'
  return null
}

/** Chỉ gửi ô có giá trị; ô trống thì máy chủ giữ giá trị của bản đang có. */
export function toSource(f: MetaForm): IngestionSource | null {
  const file = sourceFile(f)
  if (!file) return null
  const optional = Object.fromEntries((['ap_dung', 'chu_de', 'doi_tuong', 'ngay_ban_hanh', 'effective_date'] as const)
    .map((k) => [k, f[k].trim()]).filter(([, v]) => v))
  const meta: IngestionMeta = {
    doc_id: f.doc_id, so_hieu: f.so_hieu.trim(), doc_title: f.doc_title.trim(), hieu_luc: f.hieu_luc, start_part: f.start_part, ...optional,
    ...(f.hieu_luc === 'bi_sua_doi' && { bi_sua_doi_boi: f.bi_sua_doi_boi.trim() }),
  }
  return { meta, file }
}
