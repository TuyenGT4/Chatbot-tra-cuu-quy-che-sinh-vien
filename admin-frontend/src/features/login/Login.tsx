import { useState, type FormEvent } from 'react'
import { login } from '../../api/client'
import { Notice } from '../../components/ui'
import ui from '../../components/ui.module.css'
import css from './Login.module.css'

export function Login({ notice, onSuccess }: { notice: string | null; onSuccess: () => void }) {
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  async function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault()
    const form = new FormData(e.currentTarget)
    setBusy(true)
    setError(null)
    try {
      await login(String(form.get('username')).trim(), String(form.get('password')))
      onSuccess()
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
      setBusy(false)
    }
  }

  return (
    <main className={css.page}>
      <form className={css.form} onSubmit={submit}>
        <div>
          <h1>RAG Ops Console</h1>
          <p className="muted">Quản trị chatbot tra cứu quy chế sinh viên EPU</p>
        </div>
        {error ? <Notice tone="bad">{error}</Notice> : notice && <Notice tone="warn">{notice}</Notice>}
        <label>Tên đăng nhập
          <input className={ui.input} name="username" autoComplete="username" required maxLength={64} autoFocus />
        </label>
        <label>Mật khẩu
          <input className={ui.input} name="password" type="password" autoComplete="current-password" required maxLength={256} />
        </label>
        <button className={`${ui.button} ${ui.primary}`} disabled={busy}>{busy ? 'Đang kiểm tra…' : 'Đăng nhập'}</button>
      </form>
    </main>
  )
}
