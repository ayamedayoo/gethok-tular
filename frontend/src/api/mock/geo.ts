import type { LineString, Polygon } from 'geojson'

/**
 * Lingkaran sebagai poligon, KHUSUS data contoh. Di mode live, poligon zona datang dari
 * GetFeatureInfo `ga_rek` lewat backend; frontend tidak pernah menghitung zona resmi.
 */
export function circle(lat: number, lng: number, radiusKm: number, steps = 72): Polygon {
  const ring: [number, number][] = []
  const dLat = radiusKm / 110.574
  const dLng = radiusKm / (111.32 * Math.cos((lat * Math.PI) / 180))
  for (let i = 0; i <= steps; i++) {
    const t = (i / steps) * 2 * Math.PI
    ring.push([+(lng + dLng * Math.cos(t)).toFixed(6), +(lat + dLat * Math.sin(t)).toFixed(6)])
  }
  return { type: 'Polygon', coordinates: [ring] }
}

const M_PER_DEG = 110_540

function toXY([lng, lat]: number[]): [number, number] {
  return [lng * M_PER_DEG * Math.cos((lat * Math.PI) / 180), lat * M_PER_DEG]
}

/** Jarak titik ke garis dalam meter (proyeksi datar, cukup untuk skala kecamatan). */
export function distanceToLineM(point: number[], line: number[][]): number {
  const p = toXY(point)
  let best = Infinity
  for (let i = 0; i < line.length - 1; i++) {
    const a = toXY(line[i])
    const b = toXY(line[i + 1])
    const dx = b[0] - a[0]
    const dy = b[1] - a[1]
    const len = dx * dx + dy * dy
    const t = len ? Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / len)) : 0
    best = Math.min(best, Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy))
  }
  return best
}

/** Ruas pendek ±40 m arah barat–timur di sekitar satu titik, sama seperti backend untuk laporan titik. */
export function segmentAt(lat: number, lng: number, halfM = 40): LineString {
  const dLng = halfM / (M_PER_DEG * Math.cos((lat * Math.PI) / 180))
  return {
    type: 'LineString',
    coordinates: [
      [+(lng - dLng).toFixed(6), +lat.toFixed(6)],
      [+(lng + dLng).toFixed(6), +lat.toFixed(6)],
    ],
  }
}
