const SESSION_KEY = 'epu_rag_session_id'

// localStorage có thể bị chặn (chế độ riêng tư, chặn cookie bên thứ ba): khi đó widget vẫn chat được,
// chỉ không nhớ hội thoại sau khi tải lại trang.

export function loadSessionId(): string | null {
  try {
    return localStorage.getItem(SESSION_KEY)
  } catch {
    return null
  }
}

export function saveSessionId(id: string | null): void {
  try {
    if (id) localStorage.setItem(SESSION_KEY, id)
    else localStorage.removeItem(SESSION_KEY)
  } catch {
    // xem ghi chú đầu file
  }
}
