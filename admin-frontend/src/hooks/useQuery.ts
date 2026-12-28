import { useCallback, useEffect, useRef, useState } from 'react'

interface State<T> { data: T | null; error: string | null; loading: boolean }

/**
 * Tải dữ liệu mỗi khi `key` đổi. Yêu cầu cũ bị hủy nên kết quả về muộn không đè lên kết quả mới;
 * dữ liệu cũ vẫn hiển thị trong lúc tải lại.
 */
export function useQuery<T>(key: string, load: (signal: AbortSignal) => Promise<T>) {
  const [state, setState] = useState<State<T>>({ data: null, error: null, loading: true })
  const [version, setVersion] = useState(0)
  const loadRef = useRef(load)
  loadRef.current = load

  useEffect(() => {
    const controller = new AbortController()
    setState((s) => ({ ...s, error: null, loading: true }))
    loadRef.current(controller.signal).then(
      (data) => { if (!controller.signal.aborted) setState({ data, error: null, loading: false }) },
      (err: unknown) => {
        if (controller.signal.aborted) return
        setState((s) => ({ ...s, error: err instanceof Error ? err.message : String(err), loading: false }))
      },
    )
    return () => controller.abort()
  }, [key, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])
  return { ...state, reload }
}
