import { useState, type FormEvent } from 'react'
import { createUser, getUsers, updateUser } from '../../api/client'
import type { Role, User } from '../../api/types'
import { ConfirmModal, Notice, Panel, Tag } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { ROLE_LABELS, fmtDateTime } from '../../lib/format'
import css from './Ops.module.css'

const MIN_PASSWORD = 10
const ROLES = Object.entries(ROLE_LABELS) as [Role, string][]
const ROLE_NOTES: Record<Role, string> = {
  viewer: 'chỉ xem và chạy Retrieval Playground', editor: 'thêm quyền nạp văn bản, sửa chunk, bật/tắt văn bản và thử sinh câu trả lời',
  super_admin: 'toàn quyền, gồm prompt, dọn phiên và tài khoản',
}
type Change = { user: User; role: Role } | { user: User; is_active: boolean }
const message = (err: unknown) => (err instanceof Error ? err.message : String(err))

export function Users({ me, onSelfChange }: { me: string | null; onSelfChange?: () => void }) {
  const { data, error, loading, reload } = useQuery('users', getUsers)
  const [change, setChange] = useState<Change | null>(null)
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)
  const [done, setDone] = useState<string | null>(null)
  const open = (next: Change) => { setFailure(null); setDone(null); setChange(next) }

  async function confirm() {
    if (!change) return
    setBusy(true)
    setFailure(null)
    try {
      const { user, ...body } = change
      await updateUser(user.username, body)
      setDone(`Đã cập nhật ${user.username}.`)
      setChange(null)
      if (user.username === me) onSelfChange?.() // tự đổi vai trò: các nút phải khóa lại ngay
    } catch (err) {
      setFailure(message(err))
    } finally {
      setBusy(false)
      reload()
    }
  }

  return (
    <div className={css.stack}>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {done && <Notice>{done}</Notice>}
      {loading && !data && <p className={ui.empty}>Đang tải tài khoản…</p>}
      {data && (
        <div className={`${ui.panel} ${css.scroll}`}>
          <table className={ui.table}>
            <thead><tr><th>Tên đăng nhập</th><th>Vai trò</th><th>Trạng thái</th><th>Đăng nhập gần nhất</th><th><span className="sr-only">Thao tác</span></th></tr></thead>
            <tbody>
              {data.map((u) => (
                <tr key={u.username}>
                  <td className="mono">{u.username}{u.username === me && ' (bạn)'}</td>
                  <td><select className={ui.input} aria-label={`Vai trò của ${u.username}`} value={u.role} onChange={(e) => open({ user: u, role: e.target.value as Role })}>
                    {ROLES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></td>
                  <td><Tag tone={u.is_active ? 'answered' : 'error'}>{u.is_active ? 'Hoạt động' : 'Đã khóa'}</Tag></td>
                  <td className="mono">{fmtDateTime(u.last_login_at)}</td>
                  <td><button type="button" className={ui.button} disabled={u.username === me} title={u.username === me ? 'Không thể tự khóa tài khoản của mình' : undefined}
                    aria-label={`${u.is_active ? 'Khóa' : 'Mở khóa'} ${u.username}`} onClick={() => open({ user: u, is_active: !u.is_active })}>{u.is_active ? 'Khóa' : 'Mở khóa'}</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <CreateUser onCreated={(name) => { setDone(`Đã tạo tài khoản ${name}.`); reload() }} />
      {change && (
        <ConfirmModal busy={busy} error={failure} onConfirm={confirm} onClose={() => setChange(null)} danger={'is_active' in change ? !change.is_active : change.role === 'super_admin'}
          title={'role' in change ? `Đổi vai trò của ${change.user.username}?` : `${change.is_active ? 'Mở khóa' : 'Khóa'} ${change.user.username}?`}
          confirmLabel={'role' in change ? 'Đổi vai trò' : change.is_active ? 'Mở khóa' : 'Khóa tài khoản'}>
          {'role' in change ? <p>Từ {ROLE_LABELS[change.user.role]} sang <strong>{ROLE_LABELS[change.role]}</strong>: {ROLE_NOTES[change.role]}.</p>
            : <p>{change.is_active ? 'Tài khoản đăng nhập lại được bằng mật khẩu cũ.' : 'Phiên đang mở của tài khoản này mất hiệu lực ngay.'}</p>}
          <p className="muted">Thay đổi có hiệu lực ngay và được ghi vào Audit Log.</p>
        </ConfirmModal>
      )}
    </div>
  )
}

function CreateUser({ onCreated }: { onCreated: (username: string) => void }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState<Role>('viewer')
  const [busy, setBusy] = useState(false)
  const [failure, setFailure] = useState<string | null>(null)

  async function submit(e: FormEvent) {
    e.preventDefault()
    setBusy(true)
    setFailure(null)
    try {
      const user = await createUser({ username: username.trim(), password, role })
      setUsername('')
      setPassword('')
      setRole('viewer')
      onCreated(user.username)
    } catch (err) {
      setFailure(message(err))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Panel title="Tạo tài khoản">
      <form className={css.stack} onSubmit={submit}>
        <div className={css.create}>
          <label>Tên đăng nhập<input className={ui.input} required maxLength={64} autoComplete="off" value={username} onChange={(e) => setUsername(e.target.value)} /></label>
          <label>Mật khẩu (từ {MIN_PASSWORD} ký tự)<input className={ui.input} type="password" required minLength={MIN_PASSWORD} maxLength={256} autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} /></label>
          <label>Vai trò<select className={ui.input} value={role} onChange={(e) => setRole(e.target.value as Role)}>{ROLES.map(([value, label]) => <option key={value} value={value}>{label}</option>)}</select></label>
          <button className={`${ui.button} ${ui.primary}`} disabled={busy}>{busy ? 'Đang tạo…' : 'Tạo tài khoản'}</button>
        </div>
        <p className="muted">{ROLE_LABELS[role]}: {ROLE_NOTES[role]}.</p>
        {failure && <Notice tone="bad">{failure}</Notice>}
      </form>
    </Panel>
  )
}
