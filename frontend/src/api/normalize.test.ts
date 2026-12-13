import { describe, expect, it } from 'vitest'
import { normalizeResponse, responseErrorMessage } from './normalize'
import { readFileSync } from 'node:fs'
import type { VolcanoDetail, LogisticsNeeds } from './types'

const envelope = (data: unknown) => ({
  data,
  attribution: null,
  simulated: false,
})
describe('format backend utama', () => {
  it('membaca arah dan teks VONA dari fixture backend asli', () => {
    const raw = JSON.parse(readFileSync('../backend/fixtures/magma/vona_detail.json', 'utf8')).data
    const result = normalizeResponse('/api/public/volcanoes/SMR', envelope({ vona_latest: raw })) as { data: VolcanoDetail }
    expect(result.data.vona_latest?.ash_direction).toBe('Ash cloud moving to east.')
    expect(result.data.vona_latest?.text).toBe(raw.description)
    expect(result.data.vona_latest?.issued_at).toBe(raw.issued_utc)
    const fallback = normalizeResponse('/api/public/volcanoes/SMR', envelope({ vona_latest: { ...raw, vch_other: null } })) as { data: VolcanoDetail }
    expect(fallback.data.vona_latest?.ash_direction).toBe('Ash cloud moving to east.')
  })
  it('mempertahankan periode, alasan, dan komposisi logistik dari server', () => {
    const data = { label: 'Rasio BPBD', days: 7, shelters: [{ shelter_id: 's1', people: 10, composition: { balita: 2 }, items: [{ key: 'popok', jumlah: 84, alasan: 'Data komposisi' }] }] }
    expect((normalizeResponse('/api/ops/recovery/needs?days=7', envelope(data)) as { data: LogisticsNeeds }).data).toEqual(data)
  })
  it('mengambil titik gempa dari meta backend, dan mengabaikan koordinat di luar Indonesia', () => {
    const result = normalizeResponse('/api/public/alerts?limit=50', envelope([
      { id: 'a', source_type: 'EQ', meta: { lat: '-8.21', lng: '110.52', place: 'Selatan Jawa' } },
      { id: 'b', source_type: 'EQ', meta: { lat: 48.1, lng: 11.6 } },
      { id: 'c', source_type: 'GM', meta: { cities: ['KABUPATEN BANJARNEGARA'] } },
    ])) as { data: { location?: unknown }[] }
    expect(result.data[0].location).toEqual({ lat: -8.21, lng: 110.52, label: 'Selatan Jawa' })
    expect(result.data[1].location).toBeUndefined()
    expect(result.data[2].location).toBeUndefined()
  })
  it('membaca kebutuhan logistik dari hasil perhitungan server tanpa menghitung rasio ulang', () => {
    const result = normalizeResponse('/api/ops/recovery/needs', envelope({ shelters: [{
      shelter: 'Posko Uji', people: 7, items: [
        { key: 'air_minum', nama: 'Air minum', jumlah: 17.5, satuan: 'liter' },
        { key: 'masker', nama: 'Masker', jumlah: 14, satuan: 'buah' },
      ],
    }] })) as { data: { shelters: { shelter: string; items: { key: string; jumlah: number }[] }[] } }
    expect(result.data.shelters[0].shelter).toBe('Posko Uji')
    expect(result.data.shelters[0].items).toEqual([
      { key: 'air_minum', nama: 'Air minum', jumlah: 17.5, satuan: 'liter' },
      { key: 'masker', nama: 'Masker', jumlah: 14, satuan: 'buah' },
    ])
  })
  it('meneruskan teks level sumber dan tidak memberi level saat status hilang', () => {
    const result = normalizeResponse(
      '/api/public/volcanoes',
      envelope([
        {
          code: 'MER',
          name: 'Merapi',
          level: 3,
          status_text: 'Level III (Siaga)',
          level_since: '2020-11-05',
        },
        {
          code: 'XXX',
          name: 'Gunung tanpa status',
          level: null,
          status_text: null,
        },
      ]),
    ) as { data: { level: number; level_text: string; status_since: string }[] }
    expect(result.data[0]).toMatchObject({
      level: 3,
      level_text: 'Level III (Siaga)',
      status_since: '2020-11-05',
    })
    expect(result.data[1]).toMatchObject({
      level: 0,
      level_text: 'Status belum tersedia',
    })
  })
  it('menyesuaikan detail laporan bersarang tanpa menulis ulang rekomendasi', () => {
    const recommendation =
      'Tidak melakukan aktivitas.\n1. Radius sesuai sumber.'
    const result = normalizeResponse(
      '/api/public/volcanoes/MER',
      envelope({
        level: 3,
        status_text: 'Level III (Siaga)',
        var_latest: {
          laporan_terakhir: {
            noticenumber: '12',
            tanggal: '2026-12-12',
            rekomendasi: recommendation,
            visual: { deskripsi: 'Visual asli' },
            gempa: { deskripsi: ['A', 'B'] },
          },
          share: { url: 'https://example.org/report' },
        },
      }),
    ) as {
      data: {
        var_latest: { recommendation: string; issued_at: string }
        official_zone_geometry: unknown
      }
    }
    expect(result.data.var_latest.recommendation).toBe(recommendation)
    expect(result.data.var_latest.issued_at).toBe('2026-12-12')
    expect(result.data.official_zone_geometry).toBeNull()
  })
  it('membuka amplop profil petugas dan memakai nama akun jika nama tampilan absen', () => {
    expect(
      normalizeResponse(
        '/api/ops/me',
        envelope({ id: 'u1', role: 'bpbd', username: 'bpbd.sleman' }),
      ),
    ).toMatchObject({ id: 'u1', display_name: 'bpbd.sleman' })
  })
  it('menyesuaikan lokasi backend dan mempertahankan null untuk informasi yang tidak ada', () => {
    expect(
      normalizeResponse(
        '/api/public/location-check?lat=-7&lng=110',
        envelope({
          rounded: { lat: -7, lng: 110 },
          hazard: { tsunami: null },
          related_alerts: [],
        }),
      ),
    ).toMatchObject({
      data: {
        point: { lat: -7, lng: 110 },
        alerts: [],
        district: null,
        hazard: { tsunami: null },
      },
    })
  })
  it('mengenali simulasi bersarang dan status verifikasi ambigu', () => {
    expect(
      normalizeResponse(
        '/api/ops/simulation',
        envelope({
          state: { enabled: true },
          scenarios: [{ name: 'merapi_naik_awas' }],
        }),
      ),
    ).toMatchObject({
      data: { enabled: true, scenarios: [{ name: 'merapi_naik_awas' }] },
    })
    expect(
      normalizeResponse(
        '/api/public/verify',
        envelope({ result: 'ambigu', message: 'Tempel teks lengkap.' }),
      ),
    ).toMatchObject({
      data: { result: 'ambiguous', message: 'Tempel teks lengkap.' },
    })
  })
  it('menampilkan pesan FastAPI tanpa membocorkan objek mentah', () => {
    expect(
      responseErrorMessage({ detail: 'Akun dikunci sementara' }, 423),
    ).toBe('Akun dikunci sementara')
    expect(
      responseErrorMessage(
        { detail: [{ loc: ['body'], msg: 'Field required' }] },
        422,
      ),
    ).toBe('Field required')
  })
})
