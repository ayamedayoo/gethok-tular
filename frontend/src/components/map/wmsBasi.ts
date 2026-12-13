import maplibregl from 'maplibre-gl'

/**
 * Tile layer resmi lewat proksi backend membawa header `X-Data-Basi: 1` bila diambil dari cache lama
 * (server MAGMA gagal). MapLibre tidak memberi akses ke header tile, jadi tile diambil lewat protokol
 * sendiri yang membaca header itu lalu memberi tahu pendengar.
 */
export const PROTOKOL_WMS = 'gtwms'

const pendengar = new Set<(diambil: string) => void>()
let terpasang = false

export function pasangProtokolWms() {
  if (terpasang) return
  terpasang = true
  maplibregl.addProtocol(PROTOKOL_WMS, async (params, abort) => {
    const res = await fetch(params.url.slice(PROTOKOL_WMS.length + 3), { signal: abort.signal })
    if (!res.ok) throw new Error(`Layer peta ${res.status}`)
    if (res.headers.get('x-data-basi') === '1') {
      const diambil = res.headers.get('x-data-diambil') ?? ''
      pendengar.forEach((f) => f(diambil))
    }
    return { data: await res.arrayBuffer() }
  })
}

/** Template tile lewat protokol pemeriksa basi. */
export function lewatProtokolWms(url: string) {
  return `${PROTOKOL_WMS}://${url}`
}

export function saatTileBasi(f: (diambil: string) => void) {
  pendengar.add(f)
  return () => {
    pendengar.delete(f)
  }
}
