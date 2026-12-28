import type { GoldenCategory, GoldenItem } from '../api/types'

export const CATEGORY_LABELS: Record<GoldenCategory, string> = {
  dieu_khoan_le: 'Điều khoản lẻ',
  bang_cong_thuc: 'Bảng, công thức',
  tinh_huong: 'Tình huống',
  xung_dot_331_543: 'Xung đột QĐ 331/543',
  ngoai_pham_vi: 'Ngoài phạm vi',
}

/** Một mẫu thì xuất đối tượng để dán thẳng vào mảng `items`; nhiều mẫu thì xuất mảng. */
export const formatGolden = (items: GoldenItem[]): string => JSON.stringify(items.length === 1 ? items[0] : items, null, 2)

/** Gộp chunk đã tick và mã nhập tay (cách nhau bằng dấu phẩy, khoảng trắng hoặc xuống dòng), bỏ trùng. */
export const mergeChunkIds = (ticked: string[], typed: string): string[] =>
  [...new Set([...ticked, ...typed.split(/[\s,]+/).filter(Boolean)])]
