import { useCallback, useEffect, useMemo, useState, type ReactNode } from 'react'
import { api, setAccessToken } from '../api/client'
import { API_MODE } from '../api/config'
import type { Envelope, LoginResult, Role, User } from '../api/types'
import { AuthContext, type AuthValue } from './context'

// Hanya mode mock: token contoh disimpan per tab supaya demo tidak keluar saat muat ulang.
// Mode live memakai refresh token di cookie httpOnly (PRD F11).
const MOCK_SESSION_KEY = 'gethok-tular:mock-session'

async function currentUser(): Promise<User> {
  if (API_MODE === 'mock') return api.get<User>('/api/ops/me')
  const { data } = await api.get<Envelope<Omit<User, 'display_name'> & { display_name?: string }>>('/api/ops/me')
  return { ...data, display_name: data.display_name ?? data.username }
}

async function restoreSession(): Promise<User | null> {
  if (API_MODE === 'mock') {
    const token = sessionStorage.getItem(MOCK_SESSION_KEY)
    if (!token) return null
    setAccessToken(token)
  } else if (!(await api.refresh())) {
    return null
  }
  try {
    return await currentUser()
  } catch {
    setAccessToken(null)
    sessionStorage.removeItem(MOCK_SESSION_KEY)
    return null
  }
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [ready, setReady] = useState(false)

  useEffect(() => {
    let alive = true
    restoreSession().then((u) => {
      if (!alive) return
      setUser(u)
      setReady(true)
    })
    return () => {
      alive = false
    }
  }, [])

  const login = useCallback(async (username: string, password: string) => {
    const res = await api.post<LoginResult>('/api/auth/login', { username, password })
    setAccessToken(res.access_token)
    try {
      const user = API_MODE === 'mock' ? res.user : await currentUser()
      if (API_MODE === 'mock') sessionStorage.setItem(MOCK_SESSION_KEY, res.access_token)
      setUser(user)
      return user
    } catch (err) {
      setAccessToken(null)
      throw err
    }
  }, [])

  const logout = useCallback(async () => {
    try {
      await api.post('/api/auth/logout')
    } finally {
      setAccessToken(null)
      sessionStorage.removeItem(MOCK_SESSION_KEY)
      setUser(null)
    }
  }, [])

  const value = useMemo<AuthValue>(
    () => ({
      user,
      ready,
      login,
      logout,
      can: (...roles: Role[]) => Boolean(user && (user.role === 'admin' || roles.includes(user.role))),
    }),
    [user, ready, login, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}
