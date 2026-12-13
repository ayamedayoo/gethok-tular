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

/** Titik [lng, lat] di dalam cincin poligon (ray casting). */
export function insideRing([x, y]: number[], ring: number[][]): boolean {
  let inside = false
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const [xi, yi] = ring[i]
    const [xj, yj] = ring[j]
    if (yi > y !== yj > y && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside
  }
  return inside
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

const ARAH = ['utara', 'timur laut', 'timur', 'tenggara', 'selatan', 'barat daya', 'barat', 'barat laut']

function bearing(a: number[], b: number[]): number {
  const [x1, y1] = toXY(a)
  const [x2, y2] = toXY(b)
  return (Math.atan2(x2 - x1, y2 - y1) * 180) / Math.PI
}

function lengthM(a: number[], b: number[]): number {
  const [x1, y1] = toXY(a)
  const [x2, y2] = toXY(b)
  return Math.hypot(x2 - x1, y2 - y1)
}

/**
 * Instruksi belok dari geometri rute contoh (tanpa nama jalan, karena fixture tidak menyimpannya).
 * Ruas lurus digabung; belokan di bawah 40° atau ruas di bawah 60 m dianggap lurus.
 * Di mode live, instruksi datang dari Valhalla.
 */
export function turnInstructions(coords: number[][], destination: string) {
  const out: { text: string; distance_m: number }[] = []
  let heading = bearing(coords[0], coords[1])
  let text = `Mulai ke arah ${ARAH[Math.round((((heading % 360) + 360) % 360) / 45) % 8]}`
  let dist = 0
  for (let i = 0; i < coords.length - 1; i++) {
    const b = bearing(coords[i], coords[i + 1])
    const turn = ((b - heading + 540) % 360) - 180
    const seg = lengthM(coords[i], coords[i + 1])
    if (i > 0 && Math.abs(turn) >= 40 && dist >= 60) {
      out.push({ text, distance_m: Math.round(dist) })
      text = turn > 0 ? 'Belok kanan' : 'Belok kiri'
      dist = 0
    }
    heading = b
    dist += seg
  }
  out.push({ text, distance_m: Math.round(dist) })
  out.push({ text: `Tiba di ${destination}`, distance_m: 0 })
  return out
}
