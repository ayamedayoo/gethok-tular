import { describe, expect, it } from 'vitest'
import { currentMonthWib, namaBulan, prakiraanLayerName, previousMonth, qualifiedLayer, wmsLegendUrl, wmsTileUrl } from './wms'

const BASE = 'https://contoh.test/wms'

describe('wms', () => {
  it('menamai layer prakiraan tanpa angka nol di depan bulan', () => {
    expect(prakiraanLayerName({ year: 2026, month: 12 })).toBe('prakiraan_2026_12')
    expect(prakiraanLayerName({ year: 2027, month: 1 })).toBe('prakiraan_2027_1')
  })

  it('mundur ke Desember tahun sebelumnya dari Januari', () => {
    expect(previousMonth({ year: 2027, month: 1 })).toEqual({ year: 2026, month: 12 })
    expect(namaBulan({ year: 2026, month: 11 })).toBe('November 2026')
  })

  it('memakai bulan WIB, bukan UTC', () => {
    // 31 Des 2026 pukul 18.00 UTC sudah 1 Jan 2027 di WIB.
    expect(currentMonthWib(new Date('2026-12-31T18:00:00Z'))).toEqual({ year: 2027, month: 1 })
  })

  it('selalu memakai workspace pmbgi', () => {
    expect(qualifiedLayer('ga_rek', { year: 2026, month: 12 })).toBe('pmbgi:ga_rek')
    expect(qualifiedLayer('prakiraan', { year: 2026, month: 12 })).toBe('pmbgi:prakiraan_2026_12')
  })

  it('membuat template GetMap 256 px dengan bbox yang diisi MapLibre', () => {
    const url = wmsTileUrl('pmbgi:ga_rek', BASE)
    const q = new URL(url.replace('{bbox-epsg-3857}', '0,0,1,1')).searchParams
    expect(url.endsWith('&bbox={bbox-epsg-3857}')).toBe(true)
    expect(q.get('request')).toBe('GetMap')
    expect(q.get('version')).toBe('1.1.1')
    expect(q.get('srs')).toBe('EPSG:3857')
    expect(q.get('tiled')).toBe('true')
    expect(q.get('width')).toBe('256')
    expect(q.get('layers')).toBe('pmbgi:ga_rek')
  })

  it('membuat URL legenda GetLegendGraphic', () => {
    const q = new URL(wmsLegendUrl('pmbgi:KRB_GA_2023_KSP', BASE)).searchParams
    expect(q.get('request')).toBe('GetLegendGraphic')
    expect(q.get('layer')).toBe('pmbgi:KRB_GA_2023_KSP')
  })
})
