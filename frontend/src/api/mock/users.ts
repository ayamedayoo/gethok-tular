import type { User } from '../types'

/** Akun contoh untuk mode mock. Di backend asli akun di-seed dari env, bukan dari kode. */
export const MOCK_USERS: User[] = [
  { id: 'u-admin', username: 'admin', display_name: 'Admin Gethok Tular', role: 'admin', region_scope: ['*'] },
  { id: 'u-bpbd', username: 'bpbd.sleman', display_name: 'Operator BPBD Sleman', role: 'bpbd', region_scope: ['3404'] },
  { id: 'u-desa', username: 'desa.glagaharjo', display_name: 'Perangkat Desa Glagaharjo', role: 'desa', region_scope: ['3404170'] },
  { id: 'u-posko', username: 'posko.kepuharjo', display_name: 'Petugas Posko Kepuharjo', role: 'posko', region_scope: ['3404170'] },
  { id: 'u-pengamat', username: 'pengamat', display_name: 'Pengamat', role: 'pengamat', region_scope: ['*'] },
  { id: 'u-juri', username: 'juri_id', display_name: 'Dewan Juri', role: 'admin', region_scope: ['*'] },
]

const PREFIX = 'mock-token.'

export function tokenFor(user: User) {
  return `${PREFIX}${user.username}`
}

export function userFromToken(token: string | null): User | null {
  if (!token?.startsWith(PREFIX)) return null
  return MOCK_USERS.find((u) => u.username === token.slice(PREFIX.length)) ?? null
}
