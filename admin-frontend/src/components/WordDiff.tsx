import { diffWordsWithSpace } from 'diff'
import { useMemo } from 'react'
import css from './text.module.css'

/** So từng từ giữa hai bản; phần bỏ và phần thêm khác nhau cả bằng gạch, không chỉ bằng màu. */
export function WordDiff({ before, after }: { before: string; after: string }) {
  const parts = useMemo(() => diffWordsWithSpace(before, after), [before, after])
  return (
    <div className={css.diff}>
      {parts.map((p, i) => p.added ? <ins key={i}>{p.value}</ins> : p.removed ? <del key={i}>{p.value}</del> : <span key={i}>{p.value}</span>)}
    </div>
  )
}
