import { useState } from 'react'
import { Segmented } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { AuditLog } from './AuditLog'
import { EvalReports } from './EvalReports'
import { SessionCleanup } from './SessionCleanup'

type Tab = 'audit' | 'sessions' | 'eval'
const TABS: { value: Tab; label: string }[] = [
  { value: 'audit', label: 'Audit Log' }, { value: 'sessions', label: 'Dọn phiên chat' }, { value: 'eval', label: 'Báo cáo Eval' },
]

export function Ops() {
  const [tab, setTab] = useState<Tab>('audit')
  return (
    <>
      <div className={ui.pageHead}><h1>Vận hành &amp; Kiểm toán</h1><Segmented label="Mục" value={tab} options={TABS} onChange={setTab} /></div>
      {tab === 'audit' && <AuditLog />}
      {tab === 'sessions' && <SessionCleanup />}
      {tab === 'eval' && <EvalReports />}
    </>
  )
}
