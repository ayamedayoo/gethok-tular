import { normalizeResponse, responseErrorMessage } from './normalize'
import { API_BASE_URL, API_MODE } from './config'
import { noteSimulatedResponse } from './simulation'
import type { ApiErrorBody } from './types'

export class ApiError extends Error {
  readonly status: number
  readonly code: string

  constructor(status: number, code: string, message: string) {
    super(message)
    this.status = status
    this.code = code
  }
}

/** Token akses disimpan di memori saja (PRD F11); refresh token ada di cookie httpOnly. */
let accessToken: string | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

export function getAccessToken() {
  return accessToken
}

type Method = 'GET' | 'POST' | 'DELETE'

function inspect(body: unknown) {
  if (body && typeof body === 'object' && 'simulated' in body) {
    noteSimulatedResponse(Boolean((body as { simulated: unknown }).simulated))
  }
}

function toError(status: number, body: unknown): ApiError {
  const err = (body as ApiErrorBody | undefined)?.error
  return new ApiError(
    status,
    err?.code ?? 'unknown',
    responseErrorMessage(body, status),
  )
}

async function viaMock<T>(
  method: Method,
  path: string,
  body?: unknown,
): Promise<T> {
  const { handleMock } = await import('./mock')
  const res = await handleMock(method, path, body, accessToken)
  if (res.status >= 400) throw toError(res.status, res.body)
  inspect(res.body)
  return res.body as T
}

let refreshing: Promise<boolean> | null = null

async function refreshToken(): Promise<boolean> {
  refreshing ??= fetch(`${API_BASE_URL}/api/auth/refresh`, {
    method: 'POST',
    credentials: 'include',
  })
    .then(async (res) => {
      if (!res.ok) return false
      const data = (await res.json()) as { access_token: string }
      accessToken = data.access_token
      return true
    })
    .catch(() => false)
    .finally(() => {
      refreshing = null
    })
  return refreshing
}

async function viaNetwork<T>(
  method: Method,
  path: string,
  body?: unknown,
  retried = false,
): Promise<T> {
  const headers: Record<string, string> = { Accept: 'application/json' }
  if (body !== undefined) headers['Content-Type'] = 'application/json'
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`

  let res: Response
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body:
        body === undefined
          ? undefined
          : JSON.stringify(
              path === '/api/ops/simulation'
                ? {
                    enabled: (body as { enabled: boolean }).enabled,
                    scenario: (body as { scenario?: string }).scenario,
                  }
                : body,
            ),
      credentials: 'include',
    })
  } catch {
    throw new ApiError(
      0,
      'network',
      'Tidak bisa menghubungi server Gethok Tular. Periksa koneksi internet.',
    )
  }

  if (res.status === 401 && !retried && path.startsWith('/api/ops/')) {
    if (await refreshToken()) return viaNetwork<T>(method, path, body, true)
  }

  const isJson = res.headers.get('content-type')?.includes('application/json')
  const payload: unknown = isJson ? await res.json() : await res.text()
  if (!res.ok) throw toError(res.status, payload)
  inspect(payload)
  return normalizeResponse(path, payload) as T
}

function request<T>(method: Method, path: string, body?: unknown): Promise<T> {
  return API_MODE === 'mock'
    ? viaMock<T>(method, path, body)
    : viaNetwork<T>(method, path, body)
}

export const api = {
  get: <T>(path: string) => request<T>('GET', path),
  post: <T>(path: string, body?: unknown) =>
    request<T>('POST', path, body ?? {}),
  delete: <T>(path: string) => request<T>('DELETE', path),
  refresh: () =>
    API_MODE === 'mock' ? Promise.resolve(false) : refreshToken(),
}
