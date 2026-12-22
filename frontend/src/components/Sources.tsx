import { ChevronRight } from 'lucide-react'
import type { Source } from '../api/types'
import styles from './Sources.module.css'

const OCR_NOTICE = 'Đoạn này có bảng bị nhiễu khi số hóa (OCR), hãy đối chiếu bản PDF gốc.'

export function Sources({ sources }: { sources: Source[] }) {
  if (!sources.length) return null
  return (
    <details className={styles.box}>
      <summary><ChevronRight size={16} aria-hidden /> Nguồn trích dẫn ({sources.length})</summary>
      <ol>
        {sources.map((s) => (
          <li key={s.chunk_id}>
            {/* `citation` đã gồm số QĐ và Điều/Khoản, ví dụ "[số QĐ - Điều …, Khoản …]" */}
            <strong>{(s.citation || s.so_hieu || s.chunk_id).replace(/^\[|\]$/g, '')}</strong>
            {s.doc_title && <p>{s.doc_title}</p>}
            <p className={styles.meta}>
              {[s.page && `Trang ${s.page}`, s.ap_dung && `Áp dụng: ${s.ap_dung}`].filter(Boolean).join(' · ')}
            </p>
            {s.ocr_noisy_table && <p className={styles.noisy}>{OCR_NOTICE}</p>}
            {s.excerpt && <blockquote>{s.excerpt}</blockquote>}
          </li>
        ))}
      </ol>
    </details>
  )
}
