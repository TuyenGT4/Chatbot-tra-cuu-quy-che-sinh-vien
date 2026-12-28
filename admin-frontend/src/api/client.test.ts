import { describe, expect, it, vi } from 'vitest'
import { EMPTY_QUERY } from '../lib/drilldown'
import { mockFetch } from '../test/mock'
import { ApiError, clearToken, getHealth, getLogs, getOverview, getToken, logParams, login, setUnauthorizedHandler } from './client'

const signIn = async () => {
  mockFetch(() => ({ body: { access_token: 'mock-token' } }))
  await login('mock', 'mock')
}

describe('đăng nhập', () => {
  it('lưu token vào sessionStorage và gửi kèm ở lần gọi sau', async () => {
    await signIn()
    expect(getToken()).toBe('mock-token')
    const fetch = mockFetch(() => ({}))
    await getOverview('7')
    expect(fetch.mock.calls[0][0]).toBe('/api/admin/overview?days=7')
    expect(fetch.mock.calls[0][1]?.headers).toMatchObject({ Authorization: 'Bearer mock-token' })
  })

  it('401 khi đăng nhập là sai mật khẩu, không phải hết phiên', async () => {
    const expired = vi.fn()
    setUnauthorizedHandler(expired)
    mockFetch(() => ({ status: 401, body: { detail: '[MOCK] sai mật khẩu' } }))
    await expect(login('a', 'b')).rejects.toThrow('[MOCK] sai mật khẩu')
    expect(expired).not.toHaveBeenCalled()
  })

  it('429 nêu rõ giới hạn 5 lần mỗi phút và thời gian chờ', async () => {
    mockFetch(() => ({ status: 429, headers: { 'Retry-After': '42' } }))
    await expect(login('a', 'b')).rejects.toThrow(/quá 5 lần trong một phút.*42 giây/)
  })
})

describe('hết phiên', () => {
  it('401 xóa token và báo cho ứng dụng', async () => {
    await signIn()
    const expired = vi.fn()
    setUnauthorizedHandler(expired)
    mockFetch(() => ({ status: 401 }))
    await expect(getOverview('7')).rejects.toMatchObject({ status: 401 })
    expect(getToken()).toBeNull()
    expect(expired).toHaveBeenCalledOnce()
  })

  it('401 muộn của token cũ không xóa phiên mới', async () => {
    await signIn()
    const expired = vi.fn()
    setUnauthorizedHandler(expired)
    mockFetch(() => { sessionStorage.setItem('epu-rag-ops-token', 'token-moi'); return { status: 401 } })
    await expect(getOverview('7')).rejects.toBeInstanceOf(ApiError)
    expect(getToken()).toBe('token-moi')
    expect(expired).not.toHaveBeenCalled()
    clearToken()
  })
})

describe('nhật ký', () => {
  it('đọc tổng số dòng từ X-Total-Count', async () => {
    mockFetch(() => ({ body: [{ id: 1 }], headers: { 'X-Total-Count': '123' } }))
    expect(await getLogs(EMPTY_QUERY)).toEqual({ rows: [{ id: 1 }], total: 123 })
  })

  it('chỉ gửi bộ lọc đã chọn, lặp lại status', () => {
    expect(logParams(EMPTY_QUERY).toString()).toBe('limit=50&offset=0')
    const p = logParams({ ...EMPTY_QUERY, statuses: ['error', 'unverified'], search: ' a&b ', minScore: '0', warning: 'any', offset: 50 })
    expect(p.getAll('status')).toEqual(['error', 'unverified'])
    expect([p.get('search'), p.get('min_score'), p.get('has_warning'), p.get('offset')]).toEqual(['a&b', '0', 'any', '50'])
  })
})

describe('lỗi khác', () => {
  it('lấy thông báo từ detail, kể cả lỗi 422', async () => {
    mockFetch(() => ({ status: 422, body: { detail: [{ msg: 'Value error, [MOCK] trống' }] } }))
    await expect(getOverview('7')).rejects.toThrow('[MOCK] trống')
  })

  it('không nối được máy chủ', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('failed')))
    await expect(getOverview('7')).rejects.toThrow('Không kết nối được API')
    expect(await getHealth()).toBeNull()
  })
})
