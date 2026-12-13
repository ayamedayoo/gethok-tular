import { describe, expect, it } from 'vitest'
import { volcanoDetail, volcanoSummary, type VolcanoResponse } from './volcanoes'

const merapi: VolcanoResponse = {
  code: 'MER', name: 'Merapi', province: 'DI Yogyakarta', lat: -7.542, lng: 110.442,
  level: 3, status_text: 'Level III (Siaga)', level_since: '2026-07-15',
}

describe('respons gunung dari backend', () => {
  it('mempertahankan status verbatim dan menampilkan status kosong dengan aman', () => {
    expect(volcanoSummary(merapi)).toMatchObject({ level: 3, level_text: 'Level III (Siaga)', status_since: '2026-07-15' })
    expect(volcanoSummary({ ...merapi, level: null, status_text: null, level_since: null })).toMatchObject({
      level: null, level_text: 'Status belum tersedia', status_since: null,
    })
  })

  it('membaca tanggal dan rekomendasi dari struktur VAR tanpa mengambil radius dari kalimat', () => {
    const text = 'Wilayah radius 2 km dan 3 km sektor selatan dan tenggara.\nIkuti arahan petugas.'
    const report = volcanoDetail({
      ...merapi,
      magma_url: 'https://magma.esdm.go.id',
      var_latest: { laporan_terakhir: { noticenumber: '202612042400', tanggal: '2026-12-04', rekomendasi: text } },
      ven_latest: null,
      vona_latest: null,
    })
    expect(report.var_latest).toMatchObject({ issued_at: '2026-12-04', recommendation: text })
    expect(report.official_zone).toBeNull()
    expect(report.zone_mismatch).toBeNull()
  })
})
