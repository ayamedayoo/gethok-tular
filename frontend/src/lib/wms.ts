import { WMS_URL } from '../api/config'

/**
 * Layer WMS resmi dari panitia (PRD 9.4, F26). Hanya nama di daftar ini yang boleh dipakai;
 * layer lain, GetCapabilities, dan nama tanpa workspace ditolak server.
 */
export type WmsLayerId =
  | 'KRB_GA_2023_KSP'
  | 'ga_rek'
  | 'zkgt_indonesia'
  | 'krb_gempa_bumi_indonesia'
  | 'krb_tsunami_indonesia'
  | 'peta_potensi_tsunami_indonesia'
  | 'prakiraan'

export type WmsLayerDef = { id: WmsLayerId; title: string }

export const WMS_LAYERS: WmsLayerDef[] = [
  { id: 'ga_rek', title: 'Zona Rekomendasi Gunung Api' },
  { id: 'KRB_GA_2023_KSP', title: 'KRB Gunung Api' },
  { id: 'zkgt_indonesia', title: 'Zona Kerentanan Gerakan Tanah' },
  { id: 'prakiraan', title: 'Prakiraan Gerakan Tanah' },
  { id: 'krb_gempa_bumi_indonesia', title: 'KRB Gempa Bumi' },
  { id: 'krb_tsunami_indonesia', title: 'KRB Tsunami' },
  { id: 'peta_potensi_tsunami_indonesia', title: 'Potensi Tsunami' },
]

/** Batas beban yang disepakati: tile hanya diminta di zoom 8–15, tanpa prefetch. */
export const WMS_MIN_ZOOM = 8
export const WMS_MAX_ZOOM = 15

export const WMS_ATTRIBUTION = 'Layer: MAGMA Indonesia, PVMBG'

export type YearMonth = { year: number; month: number }

/** Bulan berjalan menurut WIB, karena layer prakiraan terbit per bulan kalender Indonesia. */
export function currentMonthWib(now: Date = new Date()): YearMonth {
  const parts = new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Jakarta', year: 'numeric', month: 'numeric' }).formatToParts(now)
  const get = (type: string) => Number(parts.find((p) => p.type === type)?.value)
  return { year: get('year'), month: get('month') }
}

export function previousMonth({ year, month }: YearMonth): YearMonth {
  return month === 1 ? { year: year - 1, month: 12 } : { year, month: month - 1 }
}

/** `prakiraan_2026_12`: bulan tanpa angka nol di depan (PRD F26). */
export function prakiraanLayerName({ year, month }: YearMonth) {
  return `prakiraan_${year}_${month}`
}

const BULAN = ['Januari', 'Februari', 'Maret', 'April', 'Mei', 'Juni', 'Juli', 'Agustus', 'September', 'Oktober', 'November', 'Desember']

export function namaBulan({ year, month }: YearMonth) {
  return `${BULAN[month - 1]} ${year}`
}

/** Nama layer lengkap dengan workspace, mis. `pmbgi:ga_rek`. */
export function qualifiedLayer(id: WmsLayerId, month: YearMonth) {
  return `pmbgi:${id === 'prakiraan' ? prakiraanLayerName(month) : id}`
}

/**
 * Template GetMap untuk MapLibre. `tileSize` 256 dan `tiled=true` supaya bbox sejajar grid
 * GeoWebCache di server, sehingga tile bisa diambil dari cache mereka.
 */
export function wmsTileUrl(layer: string, base: string = WMS_URL) {
  const q = new URLSearchParams({
    service: 'WMS',
    version: '1.1.1',
    request: 'GetMap',
    layers: layer,
    styles: '',
    format: 'image/png',
    transparent: 'true',
    srs: 'EPSG:3857',
    width: '256',
    height: '256',
    tiled: 'true',
  })
  // {bbox-epsg-3857} diisi MapLibre; jangan di-encode.
  return `${base}?${q.toString()}&bbox={bbox-epsg-3857}`
}

export function wmsLegendUrl(layer: string, base: string = WMS_URL) {
  const q = new URLSearchParams({
    service: 'WMS',
    version: '1.1.1',
    request: 'GetLegendGraphic',
    format: 'image/png',
    layer,
  })
  return `${base}?${q.toString()}`
}
