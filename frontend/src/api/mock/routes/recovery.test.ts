import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { operationsRoutes } from './operations'
import { recoveryRoutes } from './recovery'
import { MOCK_USERS } from '../users'
import { resetMock } from '../store'
import type { DamageReport, Envelope, GladiCalibration, GladiResult } from '../../types'

const table = compile([...operationsRoutes, ...recoveryRoutes])
const [admin, bpbd, desa, posko] = MOCK_USERS
const call = (method: string, path: string, body: unknown = {}, user = admin) =>
  dispatch(table, method, path, body, user)
const gladi = (body: unknown) => (call('POST', '/api/ops/gladi', body).body as Envelope<GladiResult>).data
const PHOTO = 'data:image/jpeg;base64,' + 'A'.repeat(400)

beforeEach(() => resetMock())

describe('gladi digital', () => {
  it('memberi label simulasi dan waktu tiba yang naik bertahap', () => {
    const r = gladi({ mode: 'foot' })
    expect(r.label).toBe('HASIL SIMULASI — perencanaan, bukan prediksi')
    const { p50, p90, p100 } = r.evacuation_minutes
    expect(p50).not.toBeNull()
    expect(p50!).toBeLessThanOrEqual(p90!)
    expect(p90!).toBeLessThanOrEqual(p100!)
    expect(r.people).toBeGreaterThan(0)
  })

  it('reaksi lebih lambat memperpanjang waktu evakuasi; kendaraan lebih cepat dari jalan kaki', () => {
    const fast = gladi({ mode: 'foot', reaction_median_min: 2 })
    const slow = gladi({ mode: 'foot', reaction_median_min: 30 })
    const car = gladi({ mode: 'car', reaction_median_min: 2 })
    expect(slow.evacuation_minutes.p90!).toBeGreaterThan(fast.evacuation_minutes.p90!)
    expect(car.evacuation_minutes.p90!).toBeLessThan(fast.evacuation_minutes.p90!)
  })

  it('tanpa check-in memakai asumsi 5 menit dan hanya BPBD yang boleh menjalankan', () => {
    const c = (call('GET', '/api/ops/gladi/calibration').body as Envelope<GladiCalibration>).data
    expect(c).toMatchObject({ source: 'bawaan', reaction_median_s: 300 })
    expect(call('POST', '/api/ops/gladi', {}, bpbd).status).toBe(200)
    expect(call('POST', '/api/ops/gladi', {}, desa).status).toBe(403)
    expect(call('POST', '/api/ops/gladi', { reaction_median_min: 999 }).status).toBe(422)
  })
})

describe('laporan kerusakan', () => {
  it('saran otomatis tetap draf sampai petugas memutuskan', () => {
    const made = call('POST', '/api/ops/damage', { photo: PHOTO, lat: -7.6, lng: 110.45, note: 'Atap runtuh' }, posko)
    expect(made.status).toBe(201)
    const r = (made.body as Envelope<DamageReport>).data
    expect(r.status).toBe('draf')
    const scores = Object.values(r.suggestion ?? {})
    expect(scores.every((v) => v >= 0 && v <= 1)).toBe(true)
    expect(scores.reduce((a, b) => a + b, 0)).toBeCloseTo(1, 1)

    expect(call('POST', `/api/ops/damage/${r.id}/verify`, { category: 'berat', confirm: true }, posko).status).toBe(403)
    expect(call('POST', `/api/ops/damage/${r.id}/verify`, { category: 'berat' }, desa).status).toBe(422)
    const done = call('POST', `/api/ops/damage/${r.id}/verify`, { category: 'sedang', confirm: true }, desa)
    expect((done.body as Envelope<DamageReport>).data).toMatchObject({ status: 'terverifikasi', verified_category: 'sedang' })
  })

  it('menolak berkas bukan gambar dan lokasi di luar Indonesia', () => {
    expect(call('POST', '/api/ops/damage', { photo: 'data:text/plain;base64,AA', lat: -7.6, lng: 110.4 }).status).toBe(422)
    expect(call('POST', '/api/ops/damage', { photo: PHOTO, lat: 40, lng: 110.4 }).status).toBe(422)
  })
})
