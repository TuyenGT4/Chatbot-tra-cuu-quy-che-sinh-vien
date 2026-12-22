export interface RawSSEEvent {
  event: string
  data: string
}

/** Tách text/event-stream thành sự kiện; dòng hoặc sự kiện bị cắt giữa hai mẩu mạng được giữ lại tới mẩu sau. */
export class SSEParser {
  private buffer = ''
  private event = 'message'
  private data: string[] = []

  push(chunk: string): RawSSEEvent[] {
    const lines = (this.buffer + chunk).split('\n')
    this.buffer = lines.pop() ?? ''
    return lines.flatMap((line) => this.line(line))
  }

  /** Gọi khi luồng kết thúc: phát nốt sự kiện cuối nếu thiếu dòng trống. */
  end(): RawSSEEvent[] {
    return [...this.push('\n'), ...this.line('')]
  }

  private line(raw: string): RawSSEEvent[] {
    const line = raw.endsWith('\r') ? raw.slice(0, -1) : raw
    if (!line) {
      const out = this.data.length ? [{ event: this.event, data: this.data.join('\n') }] : []
      this.event = 'message'
      this.data = []
      return out
    }
    if (line.startsWith(':')) return [] // chú thích giữ kết nối
    const colon = line.indexOf(':')
    const name = colon < 0 ? line : line.slice(0, colon)
    const value = colon < 0 ? '' : line.slice(colon + 1).replace(/^ /, '')
    if (name === 'event') this.event = value
    else if (name === 'data') this.data.push(value)
    return []
  }
}
