import { createContext, useContext } from 'react'
import type { Role, User } from '../api/types'

export type AuthValue = {
  user: User | null
  /** false selama sesi lama sedang dipulihkan. */
  ready: boolean
  login: (username: string, password: string) => Promise<User>
  logout: () => Promise<void>
  can: (...roles: Role[]) => boolean
}

export const AuthContext = createContext<AuthValue | null>(null)

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth harus dipakai di dalam AuthProvider')
  return value
}

export const ROLE_LABEL: Record<Role, string> = {
  admin: 'Admin',
  bpbd: 'Operator BPBD',
  desa: 'Perangkat desa',
  posko: 'Petugas posko',
  pengamat: 'Pengamat',
}
