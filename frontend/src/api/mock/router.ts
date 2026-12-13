import type { Role, User } from '../types'
import { fail, type MockResponse } from './http'

export type MockContext = {
  params: Record<string, string>
  query: URLSearchParams
  body: unknown
  user: User | null
}

export type MockRoute = {
  method: 'GET' | 'POST' | 'DELETE'
  path: string
  /** true = wajib login; array = wajib salah satu peran. */
  auth?: true | Role[]
  handler: (ctx: MockContext) => MockResponse
}

type Compiled = MockRoute & { regex: RegExp; keys: string[] }

export function compile(routes: MockRoute[]): Compiled[] {
  return routes.map((r) => {
    const keys: string[] = []
    const pattern = r.path.replace(/:([a-z_]+)/g, (_, key: string) => {
      keys.push(key)
      return '([^/]+)'
    })
    return { ...r, keys, regex: new RegExp(`^${pattern}$`) }
  })
}

export function dispatch(
  table: Compiled[],
  method: string,
  url: string,
  body: unknown,
  user: User | null,
): MockResponse {
  const [pathname, search = ''] = url.split('?')
  for (const r of table) {
    if (r.method !== method) continue
    const m = r.regex.exec(pathname)
    if (!m) continue
    if (r.auth && !user) return fail(401, 'unauthorized', 'Silakan masuk terlebih dahulu.')
    if (Array.isArray(r.auth) && user && !r.auth.includes(user.role)) {
      return fail(403, 'forbidden', 'Peran Anda tidak punya akses ke data ini.')
    }
    const params = Object.fromEntries(r.keys.map((k, i) => [k, decodeURIComponent(m[i + 1])]))
    return r.handler({ params, query: new URLSearchParams(search), body, user })
  }
  return fail(404, 'not_found', `Endpoint contoh belum ada: ${method} ${pathname}`)
}
