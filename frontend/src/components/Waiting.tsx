import { useEffect, useState } from 'react'
import { waitSuffix } from '../lib/turn'

/**
 * Dòng chờ chữ đầu tiên. Chỉ được gắn khi lượt chưa có chữ và chưa kết thúc, nên bộ đếm tự dừng khi nhận delta
 * đầu tiên, bấm dừng hoặc gặp lỗi. Tính theo đồng hồ (không đếm số lần gọi) để đúng cả khi tab bị chạy nền.
 */
export function Waiting({ className }: { className?: string }) {
  const [elapsedMs, setElapsedMs] = useState(0)
  useEffect(() => {
    const start = Date.now()
    const timer = setInterval(() => setElapsedMs(Date.now() - start), 250)
    return () => clearInterval(timer)
  }, [])
  return (
    <p className={className}>
      Đang tra cứu văn bản quy chế…
      {/* ẩn với trình đọc màn hình để không bị đọc lại mỗi giây */}
      <span aria-hidden>{waitSuffix(elapsedMs)}</span>
    </p>
  )
}
