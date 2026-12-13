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
  const form = body instanceof FormData
  // FormData (unggah foto) membawa boundary sendiri; jangan timpa Content-Type.
  if (body !== undefined && !form) headers['Content-Type'] = 'application/json'
  if (accessToken) headers.Authorization = `Bearer ${accessToken}`

  let res: Response
  try {
    res = await fetch(`${API_BASE_URL}${path}`, {
      method,
      headers,
      body:
        body === undefined
          ? undefined
          : form
            ? body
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

/** Gambar dari endpoint petugas (butuh token), sebagai object URL untuk <img>. */
async function blobUrl(path: string, retried = false): Promise<string> {
  const res = await fetch(`${API_BASE_URL}${path}`, {
    headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    credentials: 'include',
  })
  if (res.status === 401 && !retried && (await refreshToken())) return blobUrl(path, true)
  if (!res.ok) throw new ApiError(res.status, 'image', 'Foto tidak tersedia.')
  return URL.createObjectURL(await res.blob())
}

export const api = {
  get: <T>(path: string) => request<T>('GET', path),
  image: (path: string) => blobUrl(path),
  post: <T>(path: string, body?: unknown) =>
    request<T>('POST', path, body ?? {}),
  delete: <T>(path: string) => request<T>('DELETE', path),
  refresh: () =>
    API_MODE === 'mock' ? Promise.resolve(false) : refreshToken(),
}
