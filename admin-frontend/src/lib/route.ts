import { useEffect, useState } from 'react'

export type Page = 'overview' | 'traces' | 'documents' | 'chunks' | 'playground' | 'ops'
export interface Route { page: Page; traceId: number | null; docId: string | null }

const PAGES: Page[] = ['overview', 'traces', 'documents', 'chunks', 'playground', 'ops']

export function parseRoute(hash: string): Route {
  const [page, id] = hash.replace(/^#\/?/, '').split('/')
  if (!PAGES.includes(page as Page)) return { page: 'overview', traceId: null, docId: null }
  return {
    page: page as Page,
    traceId: page === 'traces' && /^[1-9]\d{0,14}$/.test(id ?? '') ? Number(id) : null,
    docId: (page === 'documents' || page === 'chunks') && /^\w+$/.test(id ?? '') ? id : null,
  }
}

export function navigate(page: Page, id?: number | string): void {
  window.location.hash = id ? `/${page}/${id}` : `/${page}`
}

export function useRoute(): Route {
  const [route, setRoute] = useState(() => parseRoute(window.location.hash))
  useEffect(() => {
    const sync = () => setRoute(parseRoute(window.location.hash))
    window.addEventListener('hashchange', sync)
    return () => window.removeEventListener('hashchange', sync)
  }, [])
  return route
}
