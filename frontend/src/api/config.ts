export const API_MODE: 'mock' | 'live' = import.meta.env.VITE_API_MODE === 'live' ? 'live' : 'mock'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL ?? '').replace(/\/$/, '')

/** Layer resmi hanya tersedia melalui backend Gethok Tular pada mode live. */
export const WMS_URL = `${API_BASE_URL || (typeof location !== 'undefined' ? location.origin : '')}/api/public/peta/wms`

export const BASEMAP_STYLE =
  import.meta.env.VITE_BASEMAP_STYLE || 'https://tiles.openfreemap.org/styles/positron'

export const SOURCE_NAME = 'MAGMA Indonesia, PVMBG'
export const DISCLAIMER = 'Gethok Tular bukan kanal peringatan resmi PVMBG.'
