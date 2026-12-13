import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
vi.mock('./config', () => ({ API_MODE: 'live', API_BASE_URL: '' }))
import { api, getAccessToken, setAccessToken } from './client'

const json = (value: unknown, status = 200) =>
  new Response(JSON.stringify(value), {
    status,
    headers: { 'content-type': 'application/json' },
  })
const envelope = (data: unknown) => ({
  data,
  attribution: null,
  simulated: false,
})
beforeEach(() => setAccessToken(null))
afterEach(() => vi.unstubAllGlobals())

describe('permintaan frontend ke backend', () => {
  it('menyesuaikan daftar gunung dari respons jaringan backend', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValue(
        json(
          envelope([
            {
              code: 'MER',
              name: 'Merapi',
              level: 3,
              status_text: 'Level III (Siaga)',
            },
          ]),
        ),
      )
    vi.stubGlobal('fetch', fetcher)
    const result = await api.get<{ data: { level_text: string }[] }>(
      '/api/public/volcanoes',
    )
    expect(result.data[0].level_text).toBe('Level III (Siaga)')
    expect(fetcher.mock.calls[0][0]).toBe('/api/public/volcanoes')
  })
  it('mengirim hanya properti SimBody yang diterima backend', async () => {
    const fetcher = vi.fn().mockResolvedValue(json(envelope({ enabled: true })))
    vi.stubGlobal('fetch', fetcher)
    await api.post('/api/ops/simulation', {
      enabled: true,
      scenario: 'merapi_naik_awas',
      confirm: true,
    })
    expect(JSON.parse(fetcher.mock.calls[0][1].body)).toEqual({
      enabled: true,
      scenario: 'merapi_naik_awas',
    })
  })
  it('memulihkan token lalu membuka profil yang dibungkus amplop', async () => {
    const fetcher = vi
      .fn()
      .mockResolvedValueOnce(json({ detail: 'Token kedaluwarsa' }, 401))
      .mockResolvedValueOnce(json({ access_token: 'token-baru' }))
      .mockResolvedValueOnce(
        json(
          envelope({
            id: 'u1',
            username: 'bpbd.sleman',
            role: 'bpbd',
            region_scope: ['3404'],
          }),
        ),
      )
    vi.stubGlobal('fetch', fetcher)
    const user = await api.get<{ username: string; display_name: string }>(
      '/api/ops/me',
    )
    expect(user.username).toBe('bpbd.sleman')
    expect(getAccessToken()).toBe('token-baru')
    expect(fetcher.mock.calls[2][1].headers.Authorization).toBe(
      'Bearer token-baru',
    )
  })
  it('menampilkan alasan penguncian akun dari FastAPI', async () => {
    vi.stubGlobal(
      'fetch',
      vi
        .fn()
        .mockResolvedValue(json({ detail: 'Akun dikunci sementara' }, 423)),
    )
    await expect(
      api.post('/api/auth/login', { username: 'admin', password: 'x' }),
    ).rejects.toThrow('Akun dikunci sementara')
  })
})
