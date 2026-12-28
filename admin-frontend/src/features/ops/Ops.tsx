import { useState } from 'react'
import { Segmented } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useCan } from '../../lib/role'
import { AuditLog } from './AuditLog'
import { EvalReports } from './EvalReports'
import { Runtime } from './Runtime'
import { SessionCleanup } from './SessionCleanup'
import { Users } from './Users'

type Tab = 'audit' | 'sessions' | 'eval' | 'runtime' | 'users'
const TABS: { value: Tab; label: string }[] = [
  { value: 'audit', label: 'Audit Log' }, { value: 'sessions', label: 'Dọn phiên chat' }, { value: 'eval', label: 'Báo cáo Eval' },
  { value: 'runtime', label: 'Runtime' },
]
const USERS_TAB: { value: Tab; label: string } = { value: 'users', label: 'Tài khoản & Phân quyền' }

export function Ops({ me = null, onSelfChange }: { me?: string | null; onSelfChange?: () => void }) {
  const manageUsers = useCan('super_admin')
  const [tab, setTab] = useState<Tab>('audit')
  return (
    <>
      <div className={ui.pageHead}><h1>Vận hành &amp; Kiểm toán</h1><Segmented label="Mục" value={tab} options={manageUsers ? [...TABS, USERS_TAB] : TABS} onChange={setTab} /></div>
      {tab === 'audit' && <AuditLog />}
      {tab === 'sessions' && <SessionCleanup />}
      {tab === 'eval' && <EvalReports />}
      {tab === 'runtime' && <Runtime />}
      {tab === 'users' && manageUsers && <Users me={me} onSelfChange={onSelfChange} />}
    </>
  )
}
