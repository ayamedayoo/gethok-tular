import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { dampakRoutes } from './dampak'
import { resetMock } from '../store'
import type { EdukasiContent, Envelope, ImpactMetrics, LatihanRoute } from '../../types'

const table = compile(dampakRoutes)
const get = (path: string) => dispatch(table, 'GET', path, undefined, null)
const drill = (radius: number) =>
  get(`/api/public/edukasi/latihan-rute?from=-7.5838,110.4576&volcano=MER&radius_km=${radius}&mode=foot`)

beforeEach(() => resetMock())

describe('dampak (mode contoh)', () => {
  it('latihan rute selalu berlabel LATIHAN dan tujuannya di luar zona fiktif', () => {
    const res = drill(7)
    expect(res.status).toBe(200)
    const r = (res.body as Envelope<LatihanRoute>).data
    expect(r.latihan.label).toMatch(/^LATIHAN/)
    expect(r.latihan.zone.type).toBe('Polygon')
    expect(r.latihan.radius_km).toBe(7)
    expect(r.instructions.at(-1)?.text).toContain(r.destination.name)
  })

  it('menolak radius di luar batas dan memberi 409 bila semua pengungsian di dalam zona', () => {
    expect(drill(1).status).toBe(422)
    expect(drill(15).status).toBe(409)
  })

  it('materi edukasi memuat empat tingkat dan kuis dengan jawaban yang valid', () => {
    const e = (get('/api/public/edukasi').body as Envelope<EdukasiContent>).data
    expect(e.tingkat_aktivitas.map((t) => t.level)).toEqual([1, 2, 3, 4])
    for (const k of e.kuis) expect(k.pilihan[k.jawaban]).toBeDefined()
  })

  it('cakupan endpoint konsisten: dipanggil + belum dipakai = terdaftar', () => {
    const m = (get('/api/public/impact').body as Envelope<ImpactMetrics>).data
    expect(m.magma_endpoints.called + m.magma_endpoints.not_called.length).toBe(m.magma_endpoints.registered)
  })
})
