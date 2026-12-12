import type { LoginResult } from '../../types'
import { fail, plain } from '../http'
import type { MockRoute } from '../router'
import { MOCK_USERS, tokenFor } from '../users'

export const authRoutes: MockRoute[] = [
  {
    method: 'POST',
    path: '/api/auth/login',
    handler: ({ body }) => {
      const { username, password } = (body ?? {}) as { username?: string; password?: string }
      const user = MOCK_USERS.find((u) => u.username === username?.trim().toLowerCase())
      if (!user || !password) {
        return fail(401, 'invalid_credentials', 'Nama pengguna atau kata sandi salah.')
      }
      const result: LoginResult = { access_token: tokenFor(user), user }
      return plain(result)
    },
  },
  { method: 'POST', path: '/api/auth/logout', handler: () => plain({ ok: true }) },
  {
    method: 'GET',
    path: '/api/ops/me',
    auth: true,
    handler: ({ user }) => plain(user),
  },
]
