import { useState } from 'react'
import { getEvalReports } from '../../api/client'
import { SafeMarkdown } from '../../components/SafeMarkdown'
import { Notice } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { fmtDateTime } from '../../lib/format'
import css from './Ops.module.css'

export function EvalReports() {
  const { data, error, loading, reload } = useQuery('eval-reports', getEvalReports)
  const [picked, setPicked] = useState<string | null>(null)
  const report = data?.reports.find((r) => r.id === picked) ?? data?.reports[0]
  return (
    <div className={css.stack}>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {loading && !data && <p className={ui.empty}>Đang tải báo cáo…</p>}
      {data?.warning && <Notice tone="warn">{data.warning}</Notice>}
      {data && report && (
        <>
          <div className={css.filters}>
            <select className={ui.input} aria-label="Báo cáo" value={report.id} onChange={(e) => setPicked(e.target.value)}>
              {data.reports.map((r) => <option key={r.id} value={r.id}>{r.title}</option>)}
            </select>
            <span className={`muted ${css.source}`}>docs/eval/{report.file}, file cập nhật {fmtDateTime(report.updated_at)}</span>
          </div>
          <article className={`${ui.panel} ${ui.panelBody}`}><SafeMarkdown text={report.markdown} /></article>
        </>
      )}
    </div>
  )
}
