import type { ReactNode } from 'react'
import type { ScoredChunk } from '../api/types'
import { fmtScore } from '../lib/format'
import css from './ChunkCard.module.css'
import { ScoreBar, Tag } from './ui'

interface Props {
  chunk: ScoredChunk
  threshold: number
  tags?: ReactNode
  /** Trace Drawer thu gọn toàn văn; Playground mở sẵn. */
  expanded?: boolean
}

export function ChunkCard({ chunk: c, threshold, tags, expanded }: Props) {
  const hasScores = c.rrf_score !== null
  return (
    <article className={css.card}>
      <div className={css.head}>
        <div className={css.title}>
          <span className="mono muted">{c.rank}</span>
          <strong>{c.citation ?? c.chunk_id}</strong>
        </div>
        <div className={`mono ${css.id}`}>{c.chunk_id}</div>
        <ScoreBar score={c.dense_score} threshold={threshold} />
        {hasScores && (
          <div className={`mono ${css.scores}`}>
            <span title={c.dense_backfilled ? 'Chunk chỉ lên từ BM25; điểm dense được tính bù' : undefined}>
              Dense <b>{c.dense_rank ? `#${c.dense_rank}` : 'tính bù'}</b>
            </span>
            <span>BM25 <b>{c.bm25_rank ? `${fmtScore(c.bm25_score, 2)} (#${c.bm25_rank})` : 'không khớp'}</b></span>
            <span>RRF <b>{fmtScore(c.rrf_score, 4)}</b></span>
          </div>
        )}
        {(tags || c.ocr_noisy_table) && (
          <div className={css.tags}>
            {tags}
            {c.ocr_noisy_table && <Tag tone="unverified" title="Đối chiếu số liệu với bản PDF gốc">Bảng OCR nhiễu</Tag>}
          </div>
        )}
      </div>
      <details className={css.text} open={expanded}>
        <summary>Toàn văn chunk</summary>
        <div>{c.text ?? 'Chunk này không còn trong cơ sở dữ liệu.'}</div>
      </details>
    </article>
  )
}
