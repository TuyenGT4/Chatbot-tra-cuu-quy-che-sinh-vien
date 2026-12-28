import { useState } from 'react'
import { ApiError, createJob, getDocuments, previewIngestion } from '../../api/client'
import type { IngestionSource, Preview } from '../../api/types'
import { Notice, Segmented } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { useCan } from '../../lib/role'
import { navigate } from '../../lib/route'
import { DiffStep } from './DiffStep'
import css from './Ingestion.module.css'
import { JobHistory, JobView } from './Jobs'
import { EMPTY_FORM, toSource, type MetaForm } from './meta'
import { MetaStep } from './MetaStep'
import { PreviewStep } from './PreviewStep'

const STEPS = ['Thông tin và file', 'Xem trước chunk', 'Khác biệt', 'Theo dõi job']
type Tab = 'new' | 'history'
const TABS: { value: Tab; label: string }[] = [{ value: 'new', label: 'Nạp mới' }, { value: 'history', label: 'Lịch sử job' }]

/** Job nằm trên URL nên tải lại trang vẫn theo dõi tiếp được; máy chủ chạy job không phụ thuộc trang này. */
export function Ingestion({ jobId, roleKnown = true, onDone }: { jobId?: string; roleKnown?: boolean; onDone: () => void }) {
  const canIngest = useCan('editor')
  const [tab, setTab] = useState<Tab>('new')
  const [step, setStep] = useState<1 | 2 | 3>(1)
  const [form, setForm] = useState<MetaForm>(EMPTY_FORM)
  // Giữ đúng đầu vào đã xem trước để gửi lại khi tạo job
  const [plan, setPlan] = useState<{ source: IngestionSource; preview: Preview } | null>(null)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<ApiError | null>(null)
  const documents = useQuery('documents', getDocuments)
  const current = jobId ? 4 : step
  const error = failure?.message ?? null

  async function attempt(work: () => Promise<void>) {
    setBusy(true)
    setFailure(null)
    try {
      await work()
    } catch (err) {
      setFailure(err instanceof ApiError ? err : new ApiError(err instanceof Error ? err.message : String(err)))
    } finally {
      setBusy(false)
    }
  }
  const preview = () => attempt(async () => {
    const source = toSource(form)
    if (!source) return
    setPlan({ source, preview: await previewIngestion(source) })
    setStep(2)
  })
  const submit = (overwrite: number | null) => attempt(async () => {
    if (!plan) return
    const job = await createJob(plan.source, plan.preview.digest, overwrite)
    setStep(1)
    setPlan(null)
    navigate('ingestion', job.job_id)
  })
  const go = (next: 1 | 2 | 3) => { setFailure(null); setStep(next) }
  const pickTab = (next: Tab) => { setTab(next); if (jobId) navigate('ingestion') }

  return (
    <>
      <div className={ui.pageHead}><h1>Nạp văn bản</h1><Segmented label="Mục" value={tab} options={TABS} onChange={pickTab} /></div>
      {roleKnown && !canIngest && <div className={css.readOnly}><Notice>Tài khoản Viewer chỉ xem được lịch sử job. Cần quyền Editor hoặc Super Admin để nạp văn bản mới.</Notice></div>}
      {(tab === 'new' || jobId) && (
        <ol className={css.steps}>
          {STEPS.map((label, i) => <li key={label} aria-current={current === i + 1 ? 'step' : undefined} className={current > i + 1 ? css.past : undefined}><span className="mono">{i + 1}</span>{label}</li>)}
        </ol>
      )}
      {jobId ? <JobView key={jobId} id={jobId} onDone={() => { setForm(EMPTY_FORM); documents.reload(); onDone() }} onLeave={() => pickTab('new')} />
        : tab === 'history' ? <JobHistory />
          : step === 1 || !plan ? <MetaStep form={form} documents={documents.data} busy={busy} error={error} onChange={(f) => { setForm(f); setFailure(null) }} onSubmit={preview} />
            : step === 2 ? <PreviewStep preview={plan.preview} onBack={() => go(1)} onNext={() => go(3)} />
              : <DiffStep preview={plan.preview} busy={busy} error={error} stale={failure?.code === 'stale_preview'} onBack={() => go(2)} onRefresh={preview} onSubmit={submit} />}
    </>
  )
}
