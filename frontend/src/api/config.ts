export const API_MODE: 'mock' | 'live' = import.meta.env.VITE_API_MODE === 'live' ? 'live' : 'mock'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

/**
 * Layer peta resmi. Mode live lewat proksi backend kita (cache, kuota, tanpa CORS ke server MAGMA);
 * mode contoh tanpa backend memanggil server MAGMA langsung. MapLibre butuh URL absolut.
 */
const WMS_PROKSI = `${API_BASE_URL || (typeof location !== 'undefined' ? location.origin : '')}/api/public/peta/wms`
export const WMS_URL =
  import.meta.env.VITE_WMS_URL ||
  (API_MODE === 'live' ? WMS_PROKSI : 'https://vsi.esdm.go.id/data/api/public/geohazard/map-layer/wms')

export const BASEMAP_STYLE =
  import.meta.env.VITE_BASEMAP_STYLE || 'https://tiles.openfreemap.org/styles/positron'

export const SOURCE_NAME = 'MAGMA Indonesia, PVMBG'
export const DISCLAIMER = 'Gethok Tular bukan kanal peringatan resmi PVMBG.'
