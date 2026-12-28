import { createContext, useContext, type ComponentProps } from 'react'
import type { Role } from '../api/types'
import { ROLE_LABELS } from './format'

const RANK: Record<Role, number> = { viewer: 0, editor: 1, super_admin: 2 }

/**
 * Chỉ để ẩn hoặc khóa nút cho đúng; quyền thật do API kiểm tra (403). App luôn đặt giá trị theo `/me`,
 * giá trị mặc định chỉ dùng khi dựng riêng một màn hình trong kiểm thử.
 */
export const RoleContext = createContext<Role>('super_admin')

export const allows = (role: Role, need: Role): boolean => RANK[role] >= RANK[need]
export const useCan = (need: Role): boolean => allows(useContext(RoleContext), need)

/** Nút thao tác ghi: thiếu quyền thì khóa và nêu vai trò cần có. */
export function GuardedButton({ need, disabled, title, ...props }: ComponentProps<'button'> & { need: Role }) {
  const allowed = useCan(need)
  return <button type="button" {...props} disabled={disabled || !allowed} title={allowed ? title : `Cần quyền ${ROLE_LABELS[need]}`} />
}
