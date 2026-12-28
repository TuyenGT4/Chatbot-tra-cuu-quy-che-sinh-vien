import { ChevronLeft, ChevronRight } from 'lucide-react'
import { useEffect, useState } from 'react'
import { PAGE_SIZE, chunkParams, getChunks, getDocuments } from '../../api/client'
import type { ChunkGroup, ChunkQuery } from '../../api/types'
import { Notice } from '../../components/ui'
import ui from '../../components/ui.module.css'
import { useQuery } from '../../hooks/useQuery'
import { CONTENT_LABELS, NONE, fmtInt } from '../../lib/format'
import { navigate } from '../../lib/route'
import { ChunkDrawer, ChunkTags } from './ChunkEditor'
import css from './Chunks.module.css'

const SEARCH_DELAY_MS = 350
const GROUPS: { value: ChunkGroup; label: string }[] = [
  { value: 'all', label: 'Tất cả' },
  { value: 'searchable', label: 'Đang tìm kiếm' },
  { value: 'noisy', label: 'Bảng OCR nhiễu' },
  { value: 'amended', label: 'Bị sửa đổi' },
  { value: 'manual', label: 'Đã sửa tay' },
]

export function Chunks({ docId, onSynced }: { docId: string | null; onSynced: (syncedAt: string | null) => void }) {
  const [search, setSearch] = useState('')
  const [filter, setFilter] = useState<Omit<ChunkQuery, 'offset'>>({ search: '', group: 'all', contentType: '' })
  const [paging, setPaging] = useState({ docId, offset: 0 })
  const [openId, setOpenId] = useState<string | null>(null)
  const documents = useQuery('documents', getDocuments)
  const offset = paging.docId === docId ? paging.offset : 0 // đổi văn bản thì về trang đầu
  const params = chunkParams({ ...filter, offset }, docId)
  const { data, error, loading, reload } = useQuery(params, (signal) => getChunks(params, signal))

  const goTo = (next: number) => setPaging({ docId, offset: next })
  const set = (patch: Partial<typeof filter>) => {
    setFilter((f) => ({ ...f, ...patch }))
    setPaging((p) => ({ ...p, offset: 0 }))
  }
  useEffect(() => {
    if (search === filter.search) return
    const timer = setTimeout(() => set({ search }), SEARCH_DELAY_MS)
    return () => clearTimeout(timer)
  }, [search, filter.search])

  return (
    <>
      <div className={ui.pageHead}><h1>Chunk Inspector</h1></div>
      <div className={css.filters}>
        <select className={`${ui.input} ${css.document}`} aria-label="Văn bản" value={docId ?? ''} onChange={(e) => navigate('chunks', e.target.value)}>
          <option value="">Mọi văn bản</option>
          {documents.data?.map((d) => <option key={d.doc_id} value={d.doc_id}>{d.so_hieu ?? d.doc_id}: {d.doc_title}</option>)}
        </select>
        <input className={`${ui.input} ${css.search}`} type="search" placeholder="Tìm trong nội dung, trích dẫn, mã chunk" aria-label="Tìm chunk"
          maxLength={200} value={search} onChange={(e) => setSearch(e.target.value)} />
        <select className={ui.input} aria-label="Loại nội dung" value={filter.contentType} onChange={(e) => set({ contentType: e.target.value })}>
          <option value="">Mọi loại nội dung</option>
          {Object.entries(CONTENT_LABELS).map(([value, label]) => <option key={value} value={value}>{label}</option>)}
        </select>
      </div>
      <div className={css.groups} role="group" aria-label="Lọc nhanh">
        {GROUPS.map((g) => (
          <button key={g.value} type="button" className={`${ui.button} ${filter.group === g.value ? ui.primary : ''}`}
            aria-pressed={filter.group === g.value} onClick={() => set({ group: g.value })}>
            {g.label}{' '}{data && <span className="mono">{fmtInt(data.counts[g.value])}</span>}
          </button>
        ))}
      </div>
      {error && <Notice tone="bad" onRetry={reload}>{error}</Notice>}
      {!data ? loading && <p className={ui.empty}>Đang tải chunk…</p> : (
        <>
          <div className={`${ui.panel} ${css.scroll}`} aria-busy={loading}>
            <table className={ui.table}>
              <thead><tr><th>Trích dẫn</th><th>Loại</th><th className={ui.num}>Trang</th><th className={ui.num}>Token</th><th>Trạng thái</th></tr></thead>
              <tbody>
                {data.rows.map((c) => (
                  <tr key={c.chunk_id} className={ui.rowLink} onClick={() => setOpenId(c.chunk_id)}>
                    <td>
                      <button type="button" className={ui.linkButton}><strong>{c.citation}</strong><span className={`mono ${css.id}`}>{c.chunk_id}</span></button>
                    </td>
                    <td>{CONTENT_LABELS[c.loai_noi_dung ?? ''] ?? c.loai_noi_dung}</td>
                    <td className={ui.num}>{c.page || NONE}</td>
                    <td className={ui.num}>{fmtInt(c.n_tokens)}</td>
                    <td><ChunkTags chunk={c} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
            {data.rows.length === 0 && <p className={ui.empty}>Không có chunk nào khớp bộ lọc.</p>}
          </div>
          <div className={css.foot}>
            <span className="mono muted">{data.rows.length === 0 ? '0' : `${offset + 1}–${offset + data.rows.length}`} / {fmtInt(data.total)} chunk</span>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang trước" disabled={offset === 0 || loading}
              onClick={() => goTo(Math.max(0, offset - PAGE_SIZE))}><ChevronLeft size={16} /></button>
            <button type="button" className={`${ui.button} ${ui.icon}`} aria-label="Trang sau" disabled={offset + PAGE_SIZE >= data.total || loading}
              onClick={() => goTo(offset + PAGE_SIZE)}><ChevronRight size={16} /></button>
          </div>
        </>
      )}
      {openId && <ChunkDrawer key={openId} id={openId} onClose={() => setOpenId(null)} onSaved={(r) => { reload(); onSynced(r.bm25_last_synced_at) }} />}
    </>
  )
}
