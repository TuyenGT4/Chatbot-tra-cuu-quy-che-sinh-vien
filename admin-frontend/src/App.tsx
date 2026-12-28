import { Blocks, FilePlus2, Files, FlaskConical, LayoutDashboard, ListTree, LogOut, MessageSquareCode, ShieldCheck } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { EXPIRED_MESSAGE, clearToken, getHealth, getMe, getOverview, getToken, setUnauthorizedHandler } from './api/client'
import type { Days, LogQuery, PromptKey } from './api/types'
import css from './App.module.css'
import { Chunks } from './features/chunks/Chunks'
import { Documents } from './features/documents/Documents'
import { Ingestion } from './features/ingestion/Ingestion'
import { Login } from './features/login/Login'
import { Ops } from './features/ops/Ops'
import { Overview } from './features/overview/Overview'
import { Playground } from './features/playground/Playground'
import { PromptOps, type Drafts } from './features/prompts/PromptOps'
import { Traces } from './features/traces/Traces'
import { Notice, Tag } from './components/ui'
import { useQuery } from './hooks/useQuery'
import { EMPTY_QUERY } from './lib/drilldown'
import { ROLE_LABELS, fmtDateTime, fmtInt, fmtSyncTime } from './lib/format'
import { RoleContext } from './lib/role'
import { navigate, useRoute, type Page } from './lib/route'

const HEALTH_INTERVAL_MS = 30_000
const NAV: { page: Page; label: string; Icon: typeof Files }[] = [
  { page: 'overview', label: 'Tổng quan', Icon: LayoutDashboard },
  { page: 'traces', label: 'Nhật ký & Trace', Icon: ListTree },
  { page: 'documents', label: 'Kho văn bản', Icon: Files },
  { page: 'ingestion', label: 'Nạp văn bản', Icon: FilePlus2 },
  { page: 'chunks', label: 'Chunk Inspector', Icon: Blocks },
  { page: 'playground', label: 'Retrieval Playground', Icon: FlaskConical },
  { page: 'prompts', label: 'Prompt Ops', Icon: MessageSquareCode },
  { page: 'ops', label: 'Vận hành & Kiểm toán', Icon: ShieldCheck },
]

export function App() {
  const [signedIn, setSignedIn] = useState(() => getToken() !== null)
  const [notice, setNotice] = useState<string | null>(null)

  useEffect(() => {
    setUnauthorizedHandler(() => { setNotice(EXPIRED_MESSAGE); setSignedIn(false) })
    return () => setUnauthorizedHandler(() => {})
  }, [])

  if (!signedIn) return <Login notice={notice} onSuccess={() => { setNotice(null); setSignedIn(true) }} />
  return <Console onLogout={() => { clearToken(); setNotice(null); setSignedIn(false) }} />
}

/** Mốc muộn hơn giữa báo cáo của thao tác vừa xong và số liệu tải từ API. */
const latest = (a: string | null, b: string | null): string | null =>
  a && b ? (Date.parse(a) >= Date.parse(b) ? a : b) : a ?? b

function Console({ onLogout }: { onLogout: () => void }) {
  const { page, traceId, docId, jobId } = useRoute()
  const me = useQuery('me', getMe)
  const role = me.data?.role ?? 'viewer' // chưa biết quyền thì khóa mọi thao tác ghi
  const [days, setDays] = useState<Days>('7') // giữ khoảng thời gian khi quay lại từ drill-down
  const [logQuery, setLogQuery] = useState(EMPTY_QUERY) // giữ bộ lọc khi chuyển màn hình
  const [seed, setSeed] = useState('')
  const [drafts, setDrafts] = useState<Drafts>({})
  const [generate, setGenerate] = useState(false)
  const health = useQuery('health', getHealth)
  const { reload } = health
  // Tải lại khi API vừa sống lại hoặc số chunk đổi; /health không có mốc đồng bộ và danh sách provider
  const chunks = health.data?.bm25_chunks ?? null
  const ops = useQuery(`ops:${chunks}`, async (signal) => (chunks === null ? null : getOverview('all', signal)))
  const [reported, setReported] = useState<string | null>(null)
  const syncedAt = latest(reported, ops.data?.system.bm25_last_synced_at ?? null)
  const providers = [...new Set(ops.data?.providers.by_provider.map((p) => p.provider))]

  useEffect(() => {
    const timer = setInterval(reload, HEALTH_INTERVAL_MS)
    return () => clearInterval(timer)
  }, [reload])

  const openPlayground = useCallback((question: string) => { setSeed(question); setGenerate(false); navigate('playground') }, [])
  const onSynced = useCallback((at: string | null) => { setReported(at); reload() }, [reload])
  const setDraft = (key: PromptKey, content: string | undefined) => setDrafts((d) => ({ ...d, [key]: content }))
  const drillDown = (query: LogQuery) => { setLogQuery(query); navigate('traces') }
  const api = health.data ? (health.data.db ? 'Hoạt động' : 'Mất kết nối DB') : health.loading ? 'Đang kiểm tra' : 'Không kết nối'

  return (
    <RoleContext value={role}>
      <div className={css.app}>
        <aside className={css.sidebar}>
          <div className={css.brand}><strong>RAG Ops Console</strong><span>Quy chế sinh viên EPU</span></div>
          <nav className={css.nav} aria-label="Điều hướng chính">
            {NAV.map(({ page: p, label, Icon }) => (
              <a key={p} href={`#/${p}`} onClick={() => { if (page !== 'playground') setGenerate(false) }} aria-current={p === page ? 'page' : undefined}><Icon size={16} aria-hidden />{label}</a>
            ))}
          </nav>
          <div className={css.foot}>
            <div><span className="muted">API</span><span className={health.data?.db ? css.ok : css.down}>{api}</span></div>
            <div><span className="muted">BM25</span><span className="mono">{health.data?.bm25_chunks == null ? '–' : `${fmtInt(health.data.bm25_chunks)} chunk`}</span></div>
            {syncedAt && <div className={css.synced} title={fmtDateTime(syncedAt)}>Đồng bộ lúc {fmtSyncTime(syncedAt)}</div>}
            {me.data && <div className={css.account}><span title={me.data.username}>{me.data.username}</span>{ROLE_LABELS[me.data.role] && <Tag tone="info">{ROLE_LABELS[me.data.role]}</Tag>}</div>}
            <button type="button" className={css.logout} onClick={onLogout}><LogOut size={15} aria-hidden />Đăng xuất</button>
          </div>
        </aside>
        <main className={css.main}>
          {me.error && <Notice tone="bad" onRetry={me.reload}>Không xác định được quyền của tài khoản, các thao tác ghi đang bị khóa. {me.error}</Notice>}
          {page === 'overview' && <Overview days={days} onDays={setDays} onDrillDown={drillDown} />}
          {page === 'traces' && <Traces query={logQuery} onQuery={setLogQuery} traceId={traceId} providers={providers} onPlayground={openPlayground} />}
          {page === 'documents' && <Documents syncedAt={syncedAt} highlight={docId} onSynced={(r) => onSynced(r.bm25_last_synced_at ?? null)} />}
          {page === 'ingestion' && <Ingestion roleKnown={me.data !== null} jobId={jobId} onDone={() => onSynced(new Date().toISOString())} />}
          {page === 'chunks' && <Chunks docId={docId} onSynced={onSynced} />}
          {page === 'playground' && <Playground key={`${seed}:${generate}`} seed={seed} generate={generate} draft={drafts.system_prompt} onDraft={(d) => setDraft('system_prompt', d || undefined)} />}
          {page === 'prompts' && <PromptOps drafts={drafts} onDraft={setDraft} onTry={() => { setGenerate(true); navigate('playground') }} />}
          {page === 'ops' && <Ops me={me.data?.username} onSelfChange={me.reload} />}
        </main>
      </div>
    </RoleContext>
  )
}
