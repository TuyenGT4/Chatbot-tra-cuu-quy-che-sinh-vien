import { Blocks, Files, FlaskConical, LayoutDashboard, ListTree, LogOut, ShieldCheck } from 'lucide-react'
import { useCallback, useEffect, useState } from 'react'
import { EXPIRED_MESSAGE, clearToken, getHealth, getOverview, getToken, setUnauthorizedHandler } from './api/client'
import type { Days, LogQuery } from './api/types'
import css from './App.module.css'
import { Chunks } from './features/chunks/Chunks'
import { Documents } from './features/documents/Documents'
import { Login } from './features/login/Login'
import { Ops } from './features/ops/Ops'
import { Overview } from './features/overview/Overview'
import { Playground } from './features/playground/Playground'
import { Traces } from './features/traces/Traces'
import { useQuery } from './hooks/useQuery'
import { EMPTY_QUERY } from './lib/drilldown'
import { fmtDateTime, fmtInt, fmtSyncTime } from './lib/format'
import { navigate, useRoute, type Page } from './lib/route'

const HEALTH_INTERVAL_MS = 30_000
const NAV: { page: Page; label: string; Icon: typeof Files }[] = [
  { page: 'overview', label: 'Tổng quan', Icon: LayoutDashboard },
  { page: 'traces', label: 'Nhật ký & Trace', Icon: ListTree },
  { page: 'documents', label: 'Kho văn bản', Icon: Files },
  { page: 'chunks', label: 'Chunk Inspector', Icon: Blocks },
  { page: 'playground', label: 'Retrieval Playground', Icon: FlaskConical },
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
  const { page, traceId, docId } = useRoute()
  const [days, setDays] = useState<Days>('7') // giữ khoảng thời gian khi quay lại từ drill-down
  const [logQuery, setLogQuery] = useState(EMPTY_QUERY) // giữ bộ lọc khi chuyển màn hình
  const [seed, setSeed] = useState('')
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

  const openPlayground = useCallback((question: string) => { setSeed(question); navigate('playground') }, [])
  const onSynced = useCallback((at: string | null) => { setReported(at); reload() }, [reload])
  const drillDown = (query: LogQuery) => { setLogQuery(query); navigate('traces') }
  const api = health.data ? (health.data.db ? 'Hoạt động' : 'Mất kết nối DB') : health.loading ? 'Đang kiểm tra' : 'Không kết nối'

  return (
    <div className={css.app}>
      <aside className={css.sidebar}>
        <div className={css.brand}><strong>RAG Ops Console</strong><span>Quy chế sinh viên EPU</span></div>
        <nav className={css.nav} aria-label="Điều hướng chính">
          {NAV.map(({ page: p, label, Icon }) => (
            <a key={p} href={`#/${p}`} aria-current={p === page ? 'page' : undefined}><Icon size={16} aria-hidden />{label}</a>
          ))}
        </nav>
        <div className={css.foot}>
          <div><span className="muted">API</span><span className={health.data?.db ? css.ok : css.down}>{api}</span></div>
          <div><span className="muted">BM25</span><span className="mono">{health.data?.bm25_chunks == null ? '–' : `${fmtInt(health.data.bm25_chunks)} chunk`}</span></div>
          {syncedAt && <div className={css.synced} title={fmtDateTime(syncedAt)}>Đồng bộ lúc {fmtSyncTime(syncedAt)}</div>}
          <button type="button" className={css.logout} onClick={onLogout}><LogOut size={15} aria-hidden />Đăng xuất</button>
        </div>
      </aside>
      <main className={css.main}>
        {page === 'overview' && <Overview days={days} onDays={setDays} onDrillDown={drillDown} />}
        {page === 'traces' && <Traces query={logQuery} onQuery={setLogQuery} traceId={traceId} providers={providers} onPlayground={openPlayground} />}
        {page === 'documents' && <Documents syncedAt={syncedAt} highlight={docId} onSynced={(r) => onSynced(r.bm25_last_synced_at ?? null)} />}
        {page === 'chunks' && <Chunks docId={docId} onSynced={onSynced} />}
        {page === 'playground' && <Playground key={seed} seed={seed} />}
        {page === 'ops' && <Ops />}
      </main>
    </div>
  )
}
