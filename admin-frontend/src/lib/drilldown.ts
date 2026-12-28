import type { LogQuery, Overview, ScoreBucket, Status } from '../api/types'
import { fmtIsoDate } from './format'

export const EMPTY_QUERY: LogQuery = {
  search: '', statuses: [], provider: '', warning: '', minScore: '', maxScore: '', maxExclusive: false,
  dateFrom: '', dateTo: '', fromOverview: false, offset: 0,
}

/**
 * Tổng quan đếm theo giờ (đúng 24 giờ, 7 × 24 giờ) còn nhật ký lọc theo ngày Việt Nam. Lấy trọn cả hai ngày ở hai đầu
 * để không thiếu lượt nào đã được đếm; nhật ký vì thế có thể nhiều hơn, thanh lọc ghi rõ điều này.
 */
function inWindow(window: Overview['window']): LogQuery {
  if (window.from === null) return EMPTY_QUERY
  return { ...EMPTY_QUERY, dateFrom: fmtIsoDate(window.from), dateTo: fmtIsoDate(window.to), fromOverview: true }
}

export const statusQuery = (window: Overview['window'], status: Status): LogQuery => ({ ...inWindow(window), statuses: [status] })

export const bucketQuery = (window: Overview['window'], { min, max }: ScoreBucket): LogQuery => ({
  ...inWindow(window),
  minScore: min === null ? '' : min.toFixed(2),
  maxScore: max === null ? '' : max.toFixed(2),
  maxExclusive: max !== null,
})

/**
 * Số REAL (float32) lớn nhất nhỏ hơn `score`. Backend lọc `top_score <= max::real` còn mỗi cột biểu đồ là [min, max),
 * nên gửi giá trị này thì lượt có điểm đúng bằng cận trên không bị lẫn sang cột bên trái.
 */
export function justBelow(score: number): number {
  const real = new Float32Array([score])
  new Uint32Array(real.buffer)[0] -= 1 // các cận đều dương nên bớt 1 đơn vị bit là số liền trước
  return real[0]
}
