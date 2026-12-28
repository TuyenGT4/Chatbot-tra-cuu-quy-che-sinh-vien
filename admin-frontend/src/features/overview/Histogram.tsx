import type { KeyboardEvent } from 'react'
import type { ScoreBucket } from '../../api/types'
import { bucketLabel, fmtInt } from '../../lib/format'
import css from './Overview.module.css'

const W = 560
const H = 190
const TOP = 34
const BASE = H - 26
const BAR = 56

/** Phân bố top_score. Các khoảng rộng khác nhau nên cột cách đều, không vẽ theo tỷ lệ trục số. */
export function Histogram({ buckets, threshold, noScore, onSelect }: {
  buckets: ScoreBucket[]; threshold: number; noScore: number; onSelect: (bucket: ScoreBucket) => void
}) {
  const peak = Math.max(1, ...buckets.map((b) => b.count))
  const slot = W / buckets.length
  // Vạch ngưỡng chỉ vẽ khi trùng một mép khoảng; ngưỡng khác thì vị trí trên trục này không có nghĩa
  const edge = buckets.findIndex((b) => b.min !== null && Math.abs(b.min - threshold) < 1e-9)
  const summary = buckets.map((b) => `${bucketLabel(b.min, b.max)}: ${b.count} lượt`).join('; ')
  return (
    <figure className={css.histogram}>
      <svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label={`Phân bố điểm cao nhất, ngưỡng ${threshold.toFixed(2)}. ${summary}`}>
        <line x1={0} x2={W} y1={BASE} y2={BASE} className={css.axis} />
        {buckets.map((b, i) => {
          const h = (b.count / peak) * (BASE - TOP - 16)
          const x = i * slot + (slot - BAR) / 2
          const below = b.max !== null && b.max <= threshold
          return (
            <g key={i} {...(b.count > 0 && {
              className: css.barLink, role: 'link', tabIndex: 0,
              'aria-label': `Xem ${b.count} lượt có điểm ${bucketLabel(b.min, b.max)} trong Nhật ký & Trace`,
              onClick: () => onSelect(b),
              onKeyDown: (e: KeyboardEvent) => { if (e.key === 'Enter') onSelect(b) },
            })}>
              <title>{`${bucketLabel(b.min, b.max)}: ${b.count} lượt`}</title>
              <rect x={i * slot + 4} y={TOP} width={slot - 8} height={H - TOP - 1} rx={4} className={css.hit} />
              {b.count > 0 && (
                <path d={`M${x},${BASE}v${-Math.max(h - 3, 0)}q0,-3 3,-3h${BAR - 6}q3,0 3,3v${Math.max(h - 3, 0)}z`}
                  className={below ? css.barBelow : css.barAbove} />
              )}
              <text x={x + BAR / 2} y={BASE - h - 6} className={css.barValue}>{fmtInt(b.count)}</text>
              <text x={x + BAR / 2} y={H - 8} className={css.barLabel}>{bucketLabel(b.min, b.max)}</text>
            </g>
          )
        })}
        {edge > 0 && (
          <g>
            <line x1={edge * slot} x2={edge * slot} y1={16} y2={BASE} className={css.threshold} />
            <text x={edge * slot} y={11} className={css.thresholdLabel}>Ngưỡng L1 {threshold.toFixed(2)}</text>
          </g>
        )}
      </svg>
      <figcaption className="muted">
        Cột xám là lượt bị chặn ở Lớp 1.{noScore > 0 && ` ${fmtInt(noScore)} lượt không có điểm.`}
      </figcaption>
    </figure>
  )
}
