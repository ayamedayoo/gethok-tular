import { beforeEach, describe, expect, it } from 'vitest'
import { compile, dispatch } from '../router'
import { MOCK_USERS } from '../users'
import { sainsRoutes } from './sains'
import { kanalRoutes, resetKanal } from './kanal'
import type {
  AbuResult,
  GuncanganResult,
  HeliResult,
  KanalStatus,
  LaharResult,
  Pelanggan,
  RantaiResult,
  SainsEnvelope,
  SarResult,
} from '../../sains'

const table = compile([...sainsRoutes, ...kanalRoutes])
const [admin, bpbd, desa, , pengamat] = MOCK_USERS
const call = (method: string, path: string, body: unknown = {}, user: (typeof MOCK_USERS)[number] | null = admin) =>
  dispatch(table, method, path, body, user)
const data = <T,>(r: { body: unknown }) => (r.body as SainsEnvelope<T>).data

beforeEach(() => resetKanal())

describe('mock sains', () => {
  it('abu: jejak kelas relatif, kecamatan terurut waktu tiba, label & Open-Meteo', () => {
    const r = call('GET', '/api/public/sains/abu?vona=latest&hours=6', {}, null)
    expect(r.status).toBe(200)
    const env = r.body as SainsEnvelope<AbuResult>
    expect(env.attribution?.source).toBe('MAGMA Indonesia, PVMBG')
    expect(env.attribution?.label).toMatch(/^ESTIMASI/)
    expect(env.attribution?.additional_sources?.[0].license).toBe('CC BY 4.0')
    expect(env.data.footprint.features.map((f) => f.properties.kelas)).toEqual(['tipis', 'sedang', 'tebal'])
    expect(env.data.kecamatan.length).toBeGreaterThan(0)
    const t = env.data.kecamatan.map((k) => k.perkiraan_tiba_jam ?? 0)
    expect([...t].sort((a, b) => a - b)).toEqual(t)
    expect(JSON.stringify(env.data)).not.toMatch(/level_text|status_baru/)
  })

  it('guncangan: what-if wajib lengkap dan MMI menurun dengan jarak', () => {
    expect(call('GET', '/api/public/sains/guncangan?lat=-8&lng=110').status).toBe(422)
    const d = data<GuncanganResult>(call('GET', '/api/public/sains/guncangan?lat=-7.7&lng=110.4&mag=6.2&depth=10'))
    expect(d.mode).toBe('what_if')
    expect(d.kecamatan[0].mmi_nilai).toBeGreaterThanOrEqual(d.kecamatan.at(-1)!.mmi_nilai)
  })

  it('rantai: menolak bukti aktivitas_gunung dan menaikkan peluang lahar saat hujan lebat', () => {
    expect(call('POST', '/api/ops/sains/rantai', { volcano_code: 'MER', bukti_tambahan: { aktivitas_gunung: 'awas' } }).status).toBe(422)
    expect(call('POST', '/api/ops/sains/rantai', { volcano_code: 'MER' }, desa).status).toBe(403)
    const kering = data<RantaiResult>(call('POST', '/api/ops/sains/rantai', { volcano_code: 'MER', prakiraan_hujan: 'tidak_hujan' }, bpbd))
    const lebat = data<RantaiResult>(call('POST', '/api/ops/sains/rantai', { volcano_code: 'MER', prakiraan_hujan: 'lebat' }, bpbd))
    expect(lebat.posterior.lahar.peluang.ya).toBeGreaterThan(kering.posterior.lahar.peluang.ya)
    expect(lebat.posterior).not.toHaveProperty('aktivitas_gunung')
    const sum = Object.values(lebat.posterior.evakuasi_terlambat.peluang).reduce((a, b) => a + b, 0)
    expect(sum).toBeCloseTo(1, 3)
  })

  it('helicorder: per jam menjumlah ke total sinyal; pengamat boleh', () => {
    const d = data<HeliResult>(call('GET', '/api/ops/sains/helicorder?volcano=MER', {}, pengamat))
    expect(d.per_jam.reduce((n, h) => n + h.jumlah, 0)).toBe(d.jumlah_sinyal)
    expect(d.label).toMatch(/bukan klasifikasi gempa resmi PVMBG/)
    expect(call('POST', '/api/ops/sains/helicorder/analyze', { nama_berkas: 'x.png', ukuran: 6e6 }).status).toBe(413)
  })

  it('lahar & SAR: label estimasi, ringkasan sesuai, atribusi Copernicus', () => {
    const l = data<LaharResult>(call('GET', '/api/public/sains/lahar?volcano=MER&hours=6', {}, null))
    const s = l.summary
    expect(s.pantau + s.waspadai_lahar + s.jauhi_sungai).toBe(l.rivers.features.length)
    expect(l.label).toMatch(/^ESTIMASI/)
    const r = call('GET', '/api/ops/sains/sar?volcano=MER', {}, desa)
    expect(r.status).toBe(403)
    const env = call('GET', '/api/ops/sains/sar?volcano=MER', {}, bpbd).body as SainsEnvelope<SarResult>
    expect(env.attribution?.copernicus).toMatch(/Contains modified Copernicus Sentinel data/)
    expect(env.data.ringkasan_kecamatan.every((k) => k.id.startsWith('3404'))).toBe(true)
  })
})

describe('mock kanal SMS/WA', () => {
  it('wajib persetujuan, nomor disamarkan, hapus menonaktifkan', () => {
    const tanpa = call('POST', '/api/ops/kanal/pelanggan', { phone: '081234567890', channel: 'sms', topic: '3404170', consent: false }, desa)
    expect(tanpa.status).toBe(422)
    const luar = call('POST', '/api/ops/kanal/pelanggan', { phone: '081234567890', channel: 'sms', topic: '3404160', consent: true }, desa)
    expect(luar.status).toBe(403)
    const ok = call('POST', '/api/ops/kanal/pelanggan', { phone: '0812-3456-7890', channel: 'sms', topic: '3404170', consent: true }, desa)
    expect(ok.status).toBe(201)
    const created = data<{ id: string; nomor: string }>(ok)
    expect(created.nomor).toBe('+62•••••7890')
    const list = data<Pelanggan[]>(call('GET', '/api/ops/kanal/pelanggan?topic=3404170', {}, desa))
    expect(list.some((p) => p.id === created.id)).toBe(true)
    expect(list.every((p) => !/\d{6,}/.test(p.nomor))).toBe(true)
    expect(call('DELETE', `/api/ops/kanal/pelanggan/${created.id}`, undefined, desa).status).toBe(200)
    const after = data<Pelanggan[]>(call('GET', '/api/ops/kanal/pelanggan?topic=3404170', {}, desa))
    expect(after.some((p) => p.id === created.id)).toBe(false)
    const st = data<KanalStatus>(call('GET', '/api/ops/kanal/status', {}, desa))
    expect(st.pelanggan.every((p) => p.topic === '3404170' || p.topic.startsWith('G:'))).toBe(true)
    expect(call('POST', '/api/ops/kanal/uji?channel=sms', {}, desa).status).toBe(403)
  })
})
